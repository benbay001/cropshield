import asyncio
import sys
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, ".")
from src.rag_graph import run_consultation

async def test():
    print("Lancement du pipeline...")
    result = await run_consultation({
        "crop": "tomate",
        "environment": "serre",
        "user_notes": "Feuilles jaunissent et taches brunes",
        "language": "fr",
        "location": "Douala"
    }, thread_id="test_streamlit2")
    
    print("--- RESULTATS ---")
    print("Vision:", result.get("has_image"))
    print("Question:", str(result.get("structured_question", ""))[:150])
    print("Hypotheses:", result.get("hypotheses", []))
    print("Confiance:", result.get("confidence_score", 0))
    print("Final answer:", str(result.get("final_answer", ""))[:300])
    print("PDF:", result.get("pdf_filename"))
    print("Consultation ID:", result.get("consultation_id"))
    print("Errors:", result.get("errors", []))

asyncio.run(test())
