import pytest

from graph.cycle_detected_exception import CycleDetectedException
from graph.dependency_graph import DependencyGraph
from graph.task_graph import TaskGraph
from model.task import Task
from model.task_state import TaskState
from service.task_dependency_scheduler import TaskDependencyScheduler


def test_task_graph_implements_dependency_graph_interface() -> None:
    graph = TaskGraph()

    assert isinstance(graph, DependencyGraph)


def test_topological_sort_respects_dependencies_and_comparator() -> None:
    graph = TaskGraph()
    graph.add_dependency("a", "b")
    tasks = [
        Task("a", "A", 1),
        Task("b", "B", 10),
        Task("c", "C", 10),
    ]

    result = graph.topological_sort(tasks)

    assert [task.get_id() for task in result] == ["b", "c", "a"]


def test_dependency_list_is_immutable() -> None:
    graph = TaskGraph()
    graph.add_dependency("a", "b")

    dependencies = graph.get_dependencies("a")
    assert dependencies == ["b"]
    with pytest.raises(TypeError):
        dependencies[0] = "c"


def test_cycle_detection_raises_custom_exception() -> None:
    graph = TaskGraph()
    graph.add_dependency("a", "b")
    graph.add_dependency("b", "a")

    with pytest.raises(CycleDetectedException, match="cycle"):
        graph.topological_sort([Task("a", "A", 1), Task("b", "B", 1)])


def test_unknown_dependency_is_rejected() -> None:
    graph = TaskGraph()
    graph.add_dependency("a", "missing")

    with pytest.raises(ValueError, match="Unknown dependency"):
        graph.topological_sort([Task("a", "A", 1)])


def test_self_dependency_is_rejected() -> None:
    with pytest.raises(ValueError, match="itself"):
        TaskGraph().add_dependency("a", "a")


def test_scheduler_schedule_uses_graph_order() -> None:
    graph = TaskGraph()
    graph.add_dependency("a", "b")
    scheduler = TaskDependencyScheduler(graph)

    result = scheduler.schedule(
        [Task("a", "A", 1), Task("b", "B", 5)]
    )

    assert [task.get_id() for task in result] == ["b", "a"]


def test_state_transitions_succeed() -> None:
    task = Task("a", "A", 1)
    scheduler = TaskDependencyScheduler(TaskGraph())

    assert task.get_state() == TaskState.PENDING
    scheduler.start(task)
    assert task.get_state() == TaskState.RUNNING
    scheduler.complete(task)
    assert task.get_state() == TaskState.COMPLETED


def test_failure_transition_succeeds() -> None:
    task = Task("a", "A", 1)
    scheduler = TaskDependencyScheduler(TaskGraph())

    scheduler.start(task)
    scheduler.fail(task)

    assert task.get_state() == TaskState.FAILED


def test_invalid_state_transition_is_rejected() -> None:
    task = Task("a", "A", 1)
    scheduler = TaskDependencyScheduler(TaskGraph())

    with pytest.raises(RuntimeError, match="running"):
        scheduler.complete(task)

    scheduler.start(task)
    with pytest.raises(RuntimeError, match="pending"):
        scheduler.start(task)


def test_duplicate_task_ids_are_rejected() -> None:
    graph = TaskGraph()
    tasks = [Task("a", "A", 1), Task("a", "A2", 2)]

    with pytest.raises(ValueError, match="unique"):
        graph.topological_sort(tasks)
