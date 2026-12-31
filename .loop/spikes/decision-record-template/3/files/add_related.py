"""Add a related list to decision 0082 in the current tree."""
import glob
p = glob.glob(".okf/decisions/0082-*.md")[0]
t = open(p).read()
t = t.replace("status: stable\n", "status: stable\nrelated:\n  - /decisions/0064-the-audit-job-reaches-bifrost-over-the-lab-tailnet.md\n  - /prototypes/decision-length/README.md\n", 1)
open(p, "w").write(t)
print(open(p).read().split("---")[1])
