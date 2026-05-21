from typing import List, Dict, Any, Optional, Tuple
from app.data.departments import DEPARTMENTS
from app.models.schemas import TriageLevel

class DepartmentMatcher:
    @staticmethod
    def find_best_department(triage_level: TriageLevel, symptoms: List[str]) -> Tuple[Optional[Dict[str, Any]], bool, Optional[Dict[str, Any]]]:
        symptoms_str = " ".join(symptoms).lower()
        
        # 1. Filter departments that accept this triage level
        eligible_depts = [d for d in DEPARTMENTS if triage_level in d["accepts_triage_levels"]]
        
        if not eligible_depts:
            return None, False, None

        # 2. Heuristic for specific departments
        best_match = None
        if any(w in symptoms_str for w in ["chest", "heart", "cardio"]):
            best_match = next((d for d in eligible_depts if "Cardiology" in d["name"]), None)
        elif any(w in symptoms_str for w in ["child", "pediatric", "minor"]):
             best_match = next((d for d in eligible_depts if "Pediatrics" in d["name"]), None)
        elif any(w in symptoms_str for w in ["anxiety", "depress", "mental", "suicid"]):
             best_match = next((d for d in eligible_depts if "Mental Health" in d["name"]), None)

        if not best_match:
            best_match = eligible_depts[0]

        # 3. Check capacity
        if best_match["available_slots"] > 0:
            return best_match, False, None
        else:
            # Find next best (fallback)
            fallback = None
            for d in eligible_depts:
                if d["department_id"] != best_match["department_id"] and d["available_slots"] > 0:
                    fallback = d
                    break
            
            return best_match, True, fallback
