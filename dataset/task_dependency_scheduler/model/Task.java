package taskdependency.model;

public class Task {
    private final String id;
    private final String name;
    private final int priority;
    private TaskState state;

    public Task(String id, String name, int priority) {
        if (id == null || id.isEmpty()) {
            throw new IllegalArgumentException("Task id must not be empty");
        }
        if (name == null || name.isEmpty()) {
            throw new IllegalArgumentException("Task name must not be empty");
        }
        this.id = id;
        this.name = name;
        this.priority = priority;
        this.state = TaskState.PENDING;
    }

    public String getId() {
        return id;
    }

    public String getName() {
        return name;
    }

    public int getPriority() {
        return priority;
    }

    public TaskState getState() {
        return state;
    }

    public void markRunning() {
        if (state != TaskState.PENDING) {
            throw new IllegalStateException("Only pending tasks can start");
        }
        state = TaskState.RUNNING;
    }

    public void markCompleted() {
        if (state != TaskState.RUNNING) {
            throw new IllegalStateException("Only running tasks can complete");
        }
        state = TaskState.COMPLETED;
    }

    public void markFailed() {
        if (state != TaskState.RUNNING) {
            throw new IllegalStateException("Only running tasks can fail");
        }
        state = TaskState.FAILED;
    }
}
