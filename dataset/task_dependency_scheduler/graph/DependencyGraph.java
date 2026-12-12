package taskdependency.graph;

import java.util.List;

public interface DependencyGraph {
    void addDependency(String taskId, String dependencyId);

    List<String> getDependencies(String taskId);
}
