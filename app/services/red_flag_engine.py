from typing import List, Optional, Tuple
from app.models.schemas import TriageLevel, PatientInput

class RedFlagEngine:
    @staticmethod
    def check_red_flags(patient: PatientInput) -> Tuple[Optional[TriageLevel], List[str]]:
        red_flags = []
        override_level = None

        symptoms_lower = [s.lower() for s in patient.symptoms]
        symptoms_str = " ".join(symptoms_lower)

        # Check (a) Chest pain + shortness of breath
        if ("chest pain" in symptoms_str or "heart pain" in symptoms_str) and \
           ("shortness of breath" in symptoms_str or "breathing difficulty" in symptoms_str):
            red_flags.append("CARDIAC_EVENT_RISK")
            override_level = TriageLevel.EMERGENCY

        # Check (b) FAST stroke indicators
        stroke_indicators = ["face drooping", "arm weakness", "speech difficulty", "slurred speech"]
        if any(indicator in symptoms_str for indicator in stroke_indicators):
            red_flags.append("STROKE_RISK")
            override_level = TriageLevel.EMERGENCY

        # Check (c) Pediatric high fever (age < 12 and fever > 39)
        # Note: We need to parse fever from symptoms or medical notes if it's there
        # For simplicity in this assessment, we look for "fever" and a value or just the flag
        has_high_fever = False
        if "fever" in symptoms_str:
            # Simple check for numbers > 39 in symptoms
            import re
            numbers = re.findall(r"(\d+(?:\.\d+)?)", symptoms_str)
            for n in numbers:
                if float(n) > 39:
                    has_high_fever = True
                    break
        
        if patient.age < 12 and has_high_fever:
            red_flags.append("PEDIATRIC_HIGH_FEVER")
            # If it's already EMERGENCY from other flags, don't downgrade to URGENT
            if override_level != TriageLevel.EMERGENCY:
                override_level = TriageLevel.URGENT

        return override_level, red_flags
