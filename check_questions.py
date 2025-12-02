import json, sys, os
p = "questions.json"
print("Working directory:", os.getcwd())
print("Path exists:", os.path.exists(p))
try:
    with open(p, "r", encoding="utf-8") as f:
        s = f.read()
    print("Length of file (chars):", len(s))
    print("First 500 chars:", repr(s[:500]))
    data = json.loads(s)
    print("Loaded JSON type:", type(data).__name__)
    if isinstance(data, list):
        print("Loaded JSON length (items):", len(data))
    else:
        print("Loaded JSON content preview:", repr(str(data)[:200]))
except Exception as e:
    print("ERROR:", type(e).__name__, e)
    sys.exit(1)
