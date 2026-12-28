# Rule packs

Blueprint is configurable: each project picks a **mechanical process** and an **electronics mode** at intake (see [`workflows/`](../workflows/README.md)). Each choice loads its own rule pack, so a CNC part is designed with CNC thinking and a module build with module thinking.

```
rules/
  mechanical/
    common.md        every mechanical part, whatever the process
    fdm.md           3D printed (FDM) parts
    cnc.md           CNC machined parts
  electronics/
    common.md        every electronics design
    custom_pcb.md    a custom PCB designed in KiCad
    modules.md       off-the-shelf modules and a wiring harness, no custom PCB
  firmware/
    common.md        the firmware, in every workflow
  sourcing/
    common.md        the BOM and the shopping list, in every workflow
  guide/
    common.md        the assembly guide, in every workflow
  architecture/
    common.md        the system architecture and the concept, in every workflow
  proofs/
    common.md        what must be proven, and with what margin, in every workflow
  domains/           rules for one kind of device, such as a multirotor
```

## Which rules an agent gets

An agent receives, in this order:

1. The [master prompt](../prompts/master_prompt.md) (hard rules R1–R17)
2. Its stage prompt from [agents.md](../prompts/agents.md)
3. The rule packs [`workflows.yaml`](../workflows/workflows.yaml) lists for its stage and the project's workflow
4. The [design skills](../skills/README.md) `workflows.yaml` lists for its stage and electronics mode, as paths. The agent opens the ones the design needs
5. The upstream skill references listed there (text-to-cad's CAD skill, for example), read from `thirdparty/`

**When rules conflict, the earlier source wins:** hard rules beat rule packs, rule packs beat the design skills, and those beat the upstream references. Within a pack, a rule in **Your rules** beats one of the default rules above it.

## Adding your own rules

Every pack ends with a `## Your rules` section. Add rules there, one per bullet, with an ID and a number wherever the rule has one:

```markdown
- **FDM-U1.** Heat-set insert holes for M3 are 4.0 mm diameter, 5.5 mm deep (my Ruthex inserts).
```

- Use the pack's prefix and a `U` for your rules (`FDM-U1`, `CNC-U1`, `PCB-U1`, `MOD-U1`), so agents can cite them and you can see where yours were applied.
- To change a default, add a rule in **Your rules** that names it: `FDM-U2. Replaces FDM-6: enclosure walls 2.4 mm.`
- A size or value you always use for one kind of part (your insert's hole, your printer's clearances) can go in the matching skill's **Your rules** instead, so it's read when that part is designed.
- A rule a script can check belongs in a gate too. A rule that only lives in a prompt is a suggestion; a rule a gate checks is enforced.

## Where the defaults come from

The mechanical defaults are condensed from text-to-cad's manufacturing references (MIT licence, © Thompson Labs Inc.: [full notice](../THIRD_PARTY_NOTICES.md)), which cite the Protolabs Network (Hubs), Protolabs and Xometry design guides. The full text is in `thirdparty/text-to-cad/skills/cad/references/` after you run [`scripts/setup_thirdparty.sh`](../scripts/setup_thirdparty.sh). Rules marked *Blueprint default* are this project's own starting values: tune them in **Your rules**.
