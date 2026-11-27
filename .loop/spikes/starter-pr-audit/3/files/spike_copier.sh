#!/usr/bin/env bash
# Does copier skip a file whose name renders empty, and does copier update move
# a pin inside that conditional file while keeping a step added below its anchor?
# Exit 0 only when both hold.
set -euo pipefail
T=$(mktemp -d)
mkdir -p "$T/tpl/t/wf"
cat > "$T/tpl/copier.yml" <<'Y'
_subdirectory: t
_templates_suffix: .jinja
ref:
  type: str
  default: v1
pr_audit:
  type: bool
  default: false
Y
cat > "$T/tpl/t/wf/{% if pr_audit %}audit.yml{% endif %}.jinja" <<'Y'
steps:
  - uses: x/y@{{ ref }}
  # anchor: add your own steps below this line.
Y
printf '%s\n' '{{ _copier_answers|to_nice_yaml }}' > "$T/tpl/t/{{ _copier_conf.answers_file }}.jinja"
git -C "$T/tpl" init -q
git -C "$T/tpl" add -A
git -C "$T/tpl" -c user.name=t -c user.email=t@t commit -qm t
C=(uvx --quiet copier)
"${C[@]}" copy --defaults --vcs-ref HEAD "git+file://$T/tpl" "$T/off"
[ ! -e "$T/off/wf/audit.yml" ] || { echo "off still wrote audit.yml"; exit 1; }
"${C[@]}" copy --defaults --vcs-ref HEAD --data pr_audit=true "git+file://$T/tpl" "$T/p"
grep -q 'x/y@v1' "$T/p/wf/audit.yml" || { echo "on did not write the pin"; exit 1; }
git -C "$T/p" init -q
printf '  - run: echo ours\n' >> "$T/p/wf/audit.yml"
git -C "$T/p" add -A
git -C "$T/p" -c user.name=t -c user.email=t@t commit -qm p
(cd "$T/p" && "${C[@]}" update --defaults --vcs-ref HEAD --data ref=v2)
if grep -q 'x/y@v2' "$T/p/wf/audit.yml" && grep -q 'echo ours' "$T/p/wf/audit.yml" && ! grep -q '<<<<<<<' "$T/p/wf/audit.yml"; then
  echo "off: no file; on: pin written; update: pin moved to v2, own step kept, no conflict"
else
  echo "update failed:"; cat "$T/p/wf/audit.yml"; exit 1
fi
