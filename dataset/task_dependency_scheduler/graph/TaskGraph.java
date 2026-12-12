package taskdependency.graph;

import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

import taskdependency.model.Task;

public class TaskGraph implements DependencyGraph {
    private final Map<String, Set<String>> dependencies = new HashMap<>();

    @Override
    public void addDependency(String taskId, String dependencyId) {
        if (taskId == null || dependencyId == null) {
            throw new IllegalArgumentException("Task ids must not be null");
        }
        if (taskId.equals(dependencyId)) {
            throw new IllegalArgumentException("A task cannot depend on itself");
        }
        dependencies.computeIfAbsent(taskId, key -> new HashSet<>()).add(dependencyId);
    }

    @Override
    public List<String> getDependencies(String taskId) {
        return Collections.unmodifiableList(
            new ArrayList<>(dependencies.getOrDefault(taskId, Collections.emptySet()))
        );
    }

    public List<Task> topologicalSort(List<Task> tasks) {
        if (tasks == null) {
            throw new IllegalArgumentException("Tasks must not be null");
        }

        Map<String, Task> taskById = new HashMap<>();
        for (Task task : tasks) {
            if (task == null || taskById.put(task.getId(), task) != null) {
                throw new IllegalArgumentException("Tasks must be unique and non-null");
            }
        }

        Map<String, Integer> indegree = new HashMap<>();
        Map<String, Set<String>> dependents = new HashMap<>();
        Comparator<Task> comparator =
            Comparator.comparingInt(Task::getPriority).reversed()
                .thenComparing(Task::getId);

        for (Task task : tasks) {
            indegree.put(task.getId(), 0);
        }
        for (Map.Entry<String, Set<String>> entry : dependencies.entrySet()) {
            String taskId = entry.getKey();
            if (!taskById.containsKey(taskId)) {
                throw new IllegalArgumentException("Unknown task id: " + taskId);
            }
            for (String dependencyId : entry.getValue()) {
                if (!taskById.containsKey(dependencyId)) {
                    throw new IllegalArgumentException(
                        "Unknown dependency id: " + dependencyId
                    );
                }
                indegree.put(taskId, indegree.get(taskId) + 1);
                dependents.computeIfAbsent(dependencyId, key -> new HashSet<>())
                    .add(taskId);
            }
        }

        List<Task> ready = new ArrayList<>();
        for (Task task : tasks) {
            if (indegree.get(task.getId()) == 0) {
                ready.add(task);
            }
        }
        ready.sort(comparator);

        List<Task> result = new ArrayList<>();
        while (!ready.isEmpty()) {
            Task task = ready.remove(0);
            result.add(task);
            List<Task> newlyReady = new ArrayList<>();
            for (String dependentId : dependents.getOrDefault(
                task.getId(), Collections.emptySet()
            )) {
                indegree.put(dependentId, indegree.get(dependentId) - 1);
                if (indegree.get(dependentId) == 0) {
                    newlyReady.add(taskById.get(dependentId));
                }
            }
            newlyReady.sort(comparator);
            ready.addAll(newlyReady);
            ready.sort(comparator);
        }

        if (result.size() != tasks.size()) {
            throw new CycleDetectedException("A dependency cycle was detected");
        }
        return result;
    }
}
