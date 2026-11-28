"""Run all code cells of the German part-6 notebook in one namespace and store the outputs in the file."""
import base64, contextlib, io, json, sys, traceback
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

path = sys.argv[1]
nb = json.load(open(path, encoding="utf-8"))
ns = {"__name__": "__main__"}
count = 0
for cell in nb["cells"]:
    if cell["cell_type"] != "code":
        continue
    count += 1
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        exec(compile("".join(cell["source"]), f"cell-{count}", "exec"), ns)
    outs = []
    if buf.getvalue():
        outs.append({"output_type": "stream", "name": "stdout", "text": buf.getvalue().splitlines(keepends=True)})
    for num in plt.get_fignums():
        b = io.BytesIO(); plt.figure(num).savefig(b, format="png", dpi=80)
        outs.append({"output_type": "display_data", "metadata": {},
                     "data": {"image/png": base64.b64encode(b.getvalue()).decode(), "text/plain": ["<Figure>"]}})
    plt.close("all")
    cell["outputs"], cell["execution_count"] = outs, count
    print(f"--- cell {count}"); print(buf.getvalue())
json.dump(nb, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1); open(path, "a").write("\n")
