package taskdependency.service;

import java.util.List;

import taskdependency.graph.TaskGraph;
import taskdependency.model.Task;

public class TaskDependencyScheduler {
    private final TaskGraph graph;

    public TaskDependencyScheduler(TaskGraph graph) {
        if (graph == null) {
            throw new IllegalArgumentException("Graph must not be null");
        }
        this.graph = graph;
    }

    public List<Task> schedule(List<Task> tasks) {
        return graph.topologicalSort(tasks);
    }

    public void start(Task task) {
        task.markRunning();
    }

    public void complete(Task task) {
        task.markCompleted();
    }

    public void fail(Task task) {
        task.markFailed();
    }
}
