# 11 · Gates

A gate is drawn as a dashed outline around the qubits it acts on, for as long
as it runs. In this lesson a single-qubit gate fires on trapped atoms, then a
two-qubit gate fires on pairs while an AOD still holds one atom of each pair.

<div class="atomdance-embed" data-src="lessons/11_gates.adm.json" data-height="360"></div>

## The code

```python
--8<-- "11_gates/main.py"
```

## What happens

- **`add_gate(name, color=)`** defines a gate type, such as `H` or `CZ`. It
  draws nothing on its own. Define your machine's gate set once, then fire it
  as often as you like.
- **`fire_gate(gate, groups, duration=)`** fires one gate instance per group,
  all at the same time. A group has one member for a single-qubit gate and two
  for a two-qubit gate. The outline is a circle around one member, a stadium
  around two, and a circle around three or more.
- **Members are traps or atoms.** Name a trap when the qubit sits in it. Name
  the atom when no trap holds it, as with the atoms the AOD carries: the
  outline then follows the atom. A group may mix both.
- **`zone=`** also lights up a zone while the gate runs.
- **A gate moves no atom**, so nothing in the sequence waits for it. Put a
  `wait_all` after a gate to hold everything until it ends. Without it, the
  next step starts while the gate is still running.

## Try it

1. Remove the first `wait_all` and watch the AOD turn on while the √X gate is
   still running.
2. Fire the CZ on traps instead of atoms: add traps at `y = 2` under the
   carried atoms and release the atoms into them first.
3. Add an `H` gate and fire it on all six atoms at once in one call.

Next: [12 · Groups](12-groups.md) moves several tweezers as one.
