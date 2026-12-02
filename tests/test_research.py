from tubeflow.research import is_fiction_topic


def test_fiction_topics_are_classified():
    assert is_fiction_topic("Horror stories")
    assert is_fiction_topic("Mysteries")
    assert not is_fiction_topic("Science and space")
