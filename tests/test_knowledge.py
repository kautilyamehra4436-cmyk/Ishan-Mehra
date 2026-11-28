import pytest
from ishan_mehra.knowledge import KnowledgeGraph
from ishan_mehra.experiments import ExperimentSpec,evaluate_experiment

def test_knowledge_graph_provenance_and_edges(tmp_path):
    g=KnowledgeGraph(tmp_path/"kg.sqlite")
    g.add_node("src1","source","Rigveda 10.129","text excerpt","edition + page")
    g.add_node("cl1","claim","Nasadiya asks an origin question","careful paraphrase","research note")
    g.link("cl1","derived_from","src1","translation requires review")
    assert g.get_node("src1")["provenance"]=="edition + page"
    assert g.neighborhood("cl1")[0]["target_id"]=="src1"
    g.close()

def test_knowledge_graph_rejects_bad_links(tmp_path):
    g=KnowledgeGraph(tmp_path/"kg.sqlite")
    with pytest.raises(ValueError): g.add_node("x","unknown","title","body","source")
    with pytest.raises(ValueError): g.link("missing","supports","missing")
    g.close()

def test_experiment_evaluation_is_descriptive():
    spec=ExperimentSpec("E1","focus improves accuracy","no change","plain baseline","matched control","accuracy",0.02,"synthetic-v1")
    result=evaluate_experiment(spec,0.70,0.74)
    assert result["threshold_met"] is True
    assert result["interpretation"]=="DESCRIPTIVE_ONLY_NO_CAUSAL_CLAIM"

def test_experiment_rejects_nan():
    spec=ExperimentSpec("E2","h","h0","base","control","score",0,"dataset-v1")
    with pytest.raises(ValueError): evaluate_experiment(spec,float("nan"),0.2)
