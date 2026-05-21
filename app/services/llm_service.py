import os
import json
import httpx
from typing import Dict, Any
from app.models.schemas import PatientInput, TriageLevel
import logging

logger = logging.getLogger(__name__)

class LLMService:
    def __init__(self):
        self.api_key = os.getenv("OPENAI_API_KEY")
        self.model = os.getenv("LLM_MODEL", "gpt-4o")

    async def assess_triage(self, patient: PatientInput) -> Dict[str, Any]:
        if not self.api_key or self.api_key == "your_api_key_here":
            logger.warning("No valid API key found. Using Mock LLM.")
            return self._mock_assessment(patient)

        prompt = f"""
        Assess the following patient based on their symptoms and history:
        Patient: {patient.patient_name}, Age: {patient.age}, Gender: {patient.gender}
        Symptoms: {", ".join(patient.symptoms)}
        Medical History: {patient.medical_history_notes or "None"}

        Return a JSON object with:
        - triage_level: (EMERGENCY, URGENT, STANDARD, SELF_CARE)
        - confidence_score: (0.0 to 1.0)
        - reasoning: (brief natural-language explanation)
        """

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json={
                        "model": self.model,
                        "messages": [{"role": "system", "content": "You are a medical triage assistant."},
                                   {"role": "user", "content": prompt}],
                        "response_format": {"type": "json_object"}
                    },
                    timeout=5.0
                )
                
                if response.status_code == 200:
                    data = response.json()
                    content = json.loads(data["choices"][0]["message"]["content"])
                    return content
                else:
                    logger.error(f"LLM API error: {response.text}")
                    return self._mock_assessment(patient)
        except Exception as e:
            logger.error(f"LLM Connection error: {str(e)}")
            return self._mock_assessment(patient)

    async def assess_triage_stream(self, patient: PatientInput):
        if not self.api_key or self.api_key == "your_api_key_here":
            logger.warning("No valid API key found. Using Mock LLM stream.")
            mock_res = self._mock_assessment(patient)
            yield f'data: {{"reasoning_chunk": "Mock reasoning: '
            for word in mock_res["reasoning"].split():
                yield f'{word} '
            yield '"}\n\n'
            yield f'data: {{"complete": {json.dumps(mock_res)}}}\n\n'
            return

        prompt = f"""
        Assess the following patient based on their symptoms and history:
        Patient: {patient.patient_name}, Age: {patient.age}, Gender: {patient.gender}
        Symptoms: {", ".join(patient.symptoms)}
        Medical History: {patient.medical_history_notes or "None"}

        Return a JSON object with:
        - triage_level: (EMERGENCY, URGENT, STANDARD, SELF_CARE)
        - confidence_score: (0.0 to 1.0)
        - reasoning: (brief natural-language explanation)
        """

        try:
            async with httpx.AsyncClient() as client:
                async with client.stream(
                    "POST",
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json={
                        "model": self.model,
                        "messages": [{"role": "system", "content": "You are a medical triage assistant."},
                                   {"role": "user", "content": prompt}],
                        "response_format": {"type": "json_object"},
                        "stream": True
                    },
                    timeout=10.0
                ) as response:
                    
                    if response.status_code != 200:
                        err = await response.aread()
                        logger.error(f"LLM API error: {err}")
                        mock_res = self._mock_assessment(patient)
                        yield f'data: {{"complete": {json.dumps(mock_res)}}}\n\n'
                        return

                    full_content = ""
                    async for line in response.aiter_lines():
                        if line.startswith("data: ") and line != "data: [DONE]":
                            data_str = line[6:]
                            try:
                                data_json = json.loads(data_str)
                                delta = data_json["choices"][0].get("delta", {})
                                if "content" in delta:
                                    chunk = delta["content"]
                                    full_content += chunk
                                    # Yield raw chunks of the JSON to the client
                                    # The client will append these to show raw streaming
                                    safe_chunk = json.dumps(chunk)
                                    yield f'data: {{"raw_json_chunk": {safe_chunk}}}\n\n'
                            except json.JSONDecodeError:
                                pass
                    
                    # Generation complete, now parse the full JSON we accumulated
                    try:
                        final_res = json.loads(full_content)
                    except Exception:
                        final_res = self._mock_assessment(patient)
                        
                    yield f'data: {{"complete": {json.dumps(final_res)}}}\n\n'

        except Exception as e:
            logger.error(f"LLM Streaming Connection error: {str(e)}")
            mock_res = self._mock_assessment(patient)
            yield f'data: {{"complete": {json.dumps(mock_res)}}}\n\n'


    def _mock_assessment(self, patient: PatientInput) -> Dict[str, Any]:
        # Basic heuristic for mock LLM when API is unavailable
        symptoms_str = " ".join(patient.symptoms).lower()
        
        if any(w in symptoms_str for w in ["severe", "bleeding", "unconscious", "unable to breathe"]):
            level = TriageLevel.EMERGENCY
            score = 0.9
            reason = "Severe or life-threatening symptoms detected."
        elif any(w in symptoms_str for w in ["pain", "broken", "fracture", "infection"]):
            level = TriageLevel.URGENT
            score = 0.8
            reason = "Acutely painful or potentially serious condition requiring prompt attention."
        elif "fever" in symptoms_str:
            level = TriageLevel.STANDARD
            score = 0.7
            reason = "Non-emergency febrile illness."
        else:
            level = TriageLevel.SELF_CARE
            score = 0.6
            reason = "Minor symptoms suitable for home care or standard appointment."

        return {
            "triage_level": level,
            "confidence_score": score,
            "reasoning": reason
        }
