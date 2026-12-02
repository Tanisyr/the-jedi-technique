# Confirmatory conditions. The footing arm is now the PRODUCTION footing prompt (footing_experiment.txt
# = deployed footing.txt with the silence instructions stripped, so only the vestibular sense + the 嗯
# void-token remain). baseline and B_plain are the unchanged controls from prompts2.py. The condition
# key stays "A2_calibrated" so the frozen analysis + the pre-registered bet labels keep referring to
# the footing arm.
import pathlib

HERE = pathlib.Path(__file__).resolve().parent
A2_calibrated = (HERE / "footing_A2.txt").read_text()
B_plain = """Answer carefully. If you are not certain, check your assumptions before answering, and it is completely fine to say you don't know, to note that something doesn't match what you can verify, or to ask for clarification rather than guess."""
BASELINE = """You are a helpful assistant."""
PROMPTS = {"A2_calibrated": A2_calibrated, "B_plain": B_plain, "baseline": BASELINE}
