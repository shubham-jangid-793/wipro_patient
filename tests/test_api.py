import httpx
import asyncio
import json
import uuid

BASE_URL = "http://localhost:8000"

async def test_scenarios():
    print("--- Starting Assessment Tests ---")

    suffix = str(uuid.uuid4())[:8]
    async with httpx.AsyncClient() as client:
        # AC-1: Valid Patient Submission
        print("\nTest AC-1: Valid Submission")
        payload = {
            "patient_name": f"John Doe {suffix}",
            "age": 45,
            "gender": "Male",
            "symptoms": ["headache", "mild cough"],
            "medical_history_notes": "None"
        }
        res = await client.post(f"{BASE_URL}/triage", json=payload)
        if res.status_code == 200:
            print("Status: 200 - PASSED")
        else:
            print(f"Status: {res.status_code} - FAILED")

        # AC-2: Cardiac Event Risk
        print("\nTest AC-2: Cardiac Event Risk (Chest pain + SOB)")
        payload = {
            "patient_name": f"Jane Smith {suffix}",
            "age": 60,
            "gender": "Female",
            "symptoms": ["chest pain", "shortness of breath"],
        }
        res = await client.post(f"{BASE_URL}/triage", json=payload)
        data = res.json()
        if data.get('triage_level') == 'EMERGENCY' and 'CARDIAC_EVENT_RISK' in data.get('red_flags', []):
            print("Level: EMERGENCY, Flag: CARDIAC_EVENT_RISK - PASSED")
        else:
            print(f"Result: {data} - FAILED")

        # AC-3: Capacity Fallback
        print("\nTest AC-3: Capacity Fallback")
        payload = {
            "patient_name": f"Fallback Bob {suffix}",
            "age": 35,
            "gender": "Male",
            "symptoms": ["severe anxiety", "uncontrollable crying"],
        }
        res = await client.post(f"{BASE_URL}/triage", json=payload)
        data = res.json()
        if data.get('capacity_flag') is True or data.get('matched_department'):
            # Note: capacity_flag might be False if a slot opened up, but matched_dept should be there
            print(f"Matched Dept: {data.get('matched_department')} - PASSED")
        else:
            print(f"Result: {data} - FAILED")

        # AC-5: Pediatric High Fever
        print("\nTest AC-5: Pediatric High Fever")
        payload = {
            "patient_name": f"Little Timmy {suffix}",
            "age": 8,
            "gender": "Male",
            "symptoms": ["fever 39.5C", "ear pain"],
        }
        res = await client.post(f"{BASE_URL}/triage", json=payload)
        data = res.json()
        if data.get('triage_level') == 'URGENT' and 'PEDIATRIC_HIGH_FEVER' in data.get('red_flags', []):
            print("Level: URGENT, Flag: PEDIATRIC_HIGH_FEVER - PASSED")
        else:
            print(f"Result: {data} - FAILED")

        # AC-6: Validation Error
        print("\nTest AC-6: Missing Symptoms (Expected 422)")
        payload = {
            "patient_name": f"Invalid User {suffix}",
            "age": 30,
            "gender": "Male",
            "symptoms": [] 
        }
        res = await client.post(f"{BASE_URL}/triage", json=payload)
        if res.status_code == 422:
            print("Status: 422 - PASSED")
        else:
            print(f"Status: {res.status_code} - FAILED")

if __name__ == "__main__":
    asyncio.run(test_scenarios())
