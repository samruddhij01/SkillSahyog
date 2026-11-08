from flask import Flask,request
def find_cycles(graph, max_length=4):
    """
    graph is a dict like: {"A": ["B"], "B": ["C"], "C": ["A"]}
    meaning A can give to B, B can give to C, C can give to A.
    Returns a list of cycles found, each cycle a list of usernames.
    """
    cycles = []

    def dfs(start, current, visited, path):
        for neighbor in graph.get(current, []):
            if neighbor == start and len(path) >= 3:
                cycles.append(path[:])
            elif neighbor not in visited and len(path) < max_length:
                visited.add(neighbor)
                path.append(neighbor)
                dfs(start, neighbor, visited, path)
                path.pop()
                visited.remove(neighbor)

    for node in graph:
        dfs(node, node, {node}, [node])

    seen = set()
    unique_cycles = []
    for cycle in cycles:
        min_index = cycle.index(min(cycle))
        rotated = tuple(cycle[min_index:] + cycle[:min_index])
        if rotated not in seen:
            seen.add(rotated)
            unique_cycles.append(list(rotated))

    return unique_cycles
app = Flask(__name__)


@app.route("/")
def health_check():
    return {"status": "ok", "service": "matcher"}

@app.route("/find-cycles", methods=["POST"])
def find_cycles_endpoint():
    data = request.get_json(silent=True)
    if not data or "graph" not in data:
        return {"error": "Send JSON with a 'graph' key"}, 400

    graph = data["graph"]
    if not isinstance(graph, dict):
        return {"error": "'graph' must be an object like {\"A\": [\"B\"]}"}, 400

    graph = {
        str(user): [str(n) for n in neighbors]
        for user, neighbors in graph.items()
    }
    
    

    cycles = find_cycles(graph)
    return {"cycles": cycles}

if __name__ == "__main__":
    app.run(debug=True, port=5000, use_reloader=False)