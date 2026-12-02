## What changed

$changes

## Other changes

$other

## Upgrade

In a project made from the starter, run `just upgrade $tag`. In any other
repository, install the CLI with the line under Install, set `ref: $tag` in
kmctl's entry in `apm.yml`, run `apm install` and `kmctl update`, and change
each workflow's `uses: JasperHG90/kmctl@` to `$tag`.

$guide

## Install

```sh
uv tool install git+https://github.com/JasperHG90/kmctl@$tag#subdirectory=packages/kmctl
```

In a workflow:

```yaml
- uses: JasperHG90/kmctl@$tag
```

$compare
