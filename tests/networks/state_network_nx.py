import numpy as np
import networkx as nx


def example_5_node_state_network_nx_graph():
    # Define some test state nodes
    nodes = {
        "0": {"connectivity": np.array([[0, 0], [0, 0]]), "interventions": 0},
        "1": {"connectivity": np.array([[0, 1], [0, 0]]), "interventions": 1},
        "2": {"connectivity": np.array([[1, 0], [0, 0]]), "interventions": 1},
        "3": {"connectivity": np.array([[1, 1], [0, 0]]), "interventions": 2},
        "4": {"connectivity": np.array([[1, 1], [1, 0]]), "interventions": 3},
    }

    # a test nx.Graph
    test_graph = nx.Graph()
    test_graph.add_nodes_from(
        (node_name, node_dict) for node_name, node_dict in nodes.items()
    )
    test_graph.add_edges_from(
        [("0", "1"), ("0", "2"), ("1", "2"), ("2", "3"), ("3", "4")]
    )

    return test_graph


def example_5_node_state_network_nx_digraph():

    # Define some test state nodes
    nodes = {
        "0": {"connectivity": np.array([[0, 0], [0, 0]]), "interventions": 0},
        "1": {"connectivity": np.array([[0, 1], [0, 0]]), "interventions": 1},
        "2": {"connectivity": np.array([[1, 0], [0, 0]]), "interventions": 1},
        "3": {"connectivity": np.array([[1, 1], [0, 0]]), "interventions": 2},
        "4": {"connectivity": np.array([[1, 1], [1, 0]]), "interventions": 3},
    }

    # a test nx.DiGraph
    test_digraph = nx.DiGraph()
    test_digraph.add_nodes_from(
        (node_name, node_dict) for node_name, node_dict in nodes.items()
    )
    test_digraph.add_edges_from(
        [("0", "1"), ("0", "2"), ("1", "2"), ("2", "3"), ("3", "4")]
    )

    return test_digraph
