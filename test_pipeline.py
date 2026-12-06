"""
test_pipeline.py
================
Test complet du pipeline multi-agents (sans image).
Vérifie que chaque agent s'exécute correctement.
"""
import asyncio
import sys
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, ".")

from src.rag_graph import run_consultation, AgentState, build_agronomic_graph


def test_graph_construction():
    """Test 1 : Le graphe se construit correctement"""
    print("[TEST 1] Construction du graphe...")
    app = build_agronomic_graph()
    nodes = list(app.get_graph().nodes.keys())
    expected = ["vision", "analyst", "retriever", "diagnostician",
                "critic", "final_writer", "archivist", "pdf_generator",
                "human_loop", "memory"]
    for n in expected:
        assert n in nodes, f"Nœud manquant: {n}"
    print(f"  OK 10 agents presents : {expected}")
    return True


def test_state_initialization():
    """Test 2 : L'état se initialise correctement"""
    print("[TEST 2] Initialisation de l'état...")
    state = AgentState(
        image_path=None, crop="tomate", environment="serre",
        user_notes="test", location=None, user_id=None,
        language="fr",
        vision_analysis=None, vision_symptoms=[], vision_confidence=0.0,
        image_base64=None, has_image=False,
        structured_question=None, question_analysis=None,
        hypotheses=[], priority_keywords=[], missing_info_initial=[],
        fusion_symptomes=None,
        search_queries=[], retrieved_chunks=[], retrieval_reasoning=None,
        total_chunks_found=0,
        draft_diagnosis=None, diagnosis_raw=None, diagnosis_reasoning=None,
        confidence_score=0.0,
        critique_report=None, needs_more_retrieval=False, missing_info=[],
        quality_score=0.0, critique_decision="ACCEPTER",
        final_answer=None, answer_format="structured",
        consultation_id=None, storage_status=None,
        pdf_path=None, pdf_filename=None,
        escalation_reason=None, human_response=None, waiting_for_human=False,
        conversation_history=[], thread_id="test", summary_context=None,
        iteration=0, max_iterations=3, errors=[],
        start_time=None, end_time=None
    )
    assert state["crop"] == "tomate"
    assert state["has_image"] == False
    assert state["iteration"] == 0
    print("  OK 48 champs initialises correctement")
    return True


def test_vision_agent_no_image():
    """Test 3 : Agent Vision gère l'absence d'image"""
    print("[TEST 3] Agent Vision (sans image)...")
    from src.rag_graph import vision_agent
    state = AgentState(
        image_path=None, crop="tomate", environment="serre",
        user_notes="test", location=None, user_id=None,
        language="fr",
        vision_analysis=None, vision_symptoms=[], vision_confidence=0.0,
        image_base64=None, has_image=False,
        structured_question=None, question_analysis=None,
        hypotheses=[], priority_keywords=[], missing_info_initial=[],
        fusion_symptomes=None,
        search_queries=[], retrieved_chunks=[], retrieval_reasoning=None,
        total_chunks_found=0,
        draft_diagnosis=None, diagnosis_raw=None, diagnosis_reasoning=None,
        confidence_score=0.0,
        critique_report=None, needs_more_retrieval=False, missing_info=[],
        quality_score=0.0, critique_decision="ACCEPTER",
        final_answer=None, answer_format="structured",
        consultation_id=None, storage_status=None,
        pdf_path=None, pdf_filename=None,
        escalation_reason=None, human_response=None, waiting_for_human=False,
        conversation_history=[], thread_id="test", summary_context=None,
        iteration=0, max_iterations=3, errors=[],
        start_time=None, end_time=None
    )
    result = vision_agent(state)
    assert result["has_image"] == False
    assert result["vision_analysis"] == "Aucune image fournie"
    assert len(result["errors"]) > 0
    print("  OK Gere correctement l'absence d'image")
    return True


async def test_full_pipeline():
    """Test 4 : Pipeline complet (sans image, avec LLM Groq)"""
    print("[TEST 4] Pipeline complet (vision sans image -> analyste)...")
    try:
        result = await run_consultation({
            "crop": "tomate",
            "environment": "serre",
            "user_notes": "Feuilles jaunissent et tombent, taches brunes sur les tiges",
            "language": "fr",
            "location": "Douala, Cameroun"
        }, thread_id="test_full")
        
        print(f"  Vision analysis: {str(result.get('vision_analysis', 'N/A'))[:80]}")
        print(f"  Vision symptoms: {result.get('vision_symptoms', [])}")
        print(f"  Structured Q: {str(result.get('structured_question', 'N/A'))[:80]}...")
        print(f"  Hypotheses: {result.get('hypotheses', [])[:3]}")
        print(f"  Confidence: {result.get('confidence_score', 0):.0%}")
        print(f"  Iteration: {result.get('iteration', 0)}")
        print(f"  Errors: {result.get('errors', [])}")
        
        assert result.get("structured_question") is not None
        print("  OK Pipeline complet execute avec succes")
        return True
    except Exception as e:
        print(f"  FAIL Erreur: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    print("=" * 60)
    print("TESTS DU PIPELINE MULTI-AGENTS AGRICOLE")
    print("=" * 60)
    
    results = []
    
    # Tests synchrones
    results.append(("Graph construction", test_graph_construction()))
    results.append(("State initialization", test_state_initialization()))
    results.append(("Vision agent (no image)", test_vision_agent_no_image()))
    
    # Test asynchrone (avec LLM)
    results.append(("Full pipeline", asyncio.run(test_full_pipeline())))
    
    print("\n" + "=" * 60)
    print("RÉSULTATS :")
    print("=" * 60)
    for name, ok in results:
        status = "PASS" if ok else "FAIL"
        print(f"  {status} - {name}")
    
    total = len(results)
    passed = sum(1 for _, ok in results if ok)
    print(f"\n{passed}/{total} tests réussis")


if __name__ == "__main__":
    main()
