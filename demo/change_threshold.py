from core.halt import crossover, load_assumptions, loss_if_wrong_pass
from demo.presets import PRESETS
from demo.show import show
from swarm.run import run
from synthetic.generate import generate

if __name__ == "__main__":
    a = load_assumptions()
    case = generate(**PRESETS["threshold"])
    print(f"loss if wrong pass: Rs {float(loss_if_wrong_pass(a)):.0f}")
    print(f"officer cost 900  -> crossover {float(crossover(a)):.4f}  (900 / 40000)")
    show("threshold, officer cost Rs 900", run(case, a))
    b = {**a, "officer_hour_inr": 2000}
    print(f"officer cost 2000 -> crossover {float(crossover(b)):.4f}  (2000 / 40000)")
    show("threshold, officer cost Rs 2000", run(case, b))
