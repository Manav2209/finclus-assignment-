from demo.presets import PRESETS
from demo.show import show
from swarm.run import run
from synthetic.generate import generate

if __name__ == "__main__":
    show("refuse", run(generate(**PRESETS["refuse"])))
