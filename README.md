# R2Tools

Blender addon that combines **ShapeR2**, **VertR2**, and **WeightR2** into a single panel. It provides tools for shape keys, vertex operations, and vertex group (weight) management.

**Location:** View3D → Sidebar (N-panel) → **R2Tools** tab  
**Blender:** 4.5+  
**Author:** r2detta

---

## Installation

1. In Blender: **Edit → Preferences → Add-ons**
2. Click **Install…** and select `R2Tools.py`
3. Enable **R2Tools** in the add-on list
4. Open the sidebar (N) in the 3D Viewport and switch to the **R2Tools** tab

---

## Panels & Tools

### Shape Keys

- **Shape key list** — View and switch between shape keys on the active mesh.
- **Create Symmetry** — Duplicates the active shape key, renames it (e.g. `.L` ↔ `.R`), and mirrors it. Useful for left/right facial or body shape keys.

### Shape Key Transfer

Copy shape keys (and optionally drivers) from one mesh to another. The **target** is the active object; the **source** is chosen in the panel.

- **Enable** — Turn shape key transfer on for the active object and set the source.
- **Transfer Mode**
  - **Full Transfer** — Copies full shape key data (vertex positions). Source and target must have the **same vertex count**.
  - **Names Only** — Creates shape keys with the same names and values but no vertex data (e.g. for different topology).
- **Auto Transfer All** — Option to transfer all shape keys in one go.
- **Only Selected Vertices** — When using Full Transfer, only selected source vertices are used; their data is written to the same vertex indices on the target.
- **Transfer All** — Runs a full or names-only transfer for all shape keys, depending on the mode.
- **Transfer Drivers** — Copies drivers from the source’s shape keys to the target’s **matching** shape key names (e.g. for rig-driven expressions).
- **Per-shape-key buttons** — Transfer a single shape key (full data or name only) from the list.

### Vertex Transfer

Copy vertex **positions** from a source mesh to a target mesh by **vertex index**. Useful when you have two meshes with the same topology (e.g. from another app or a retopology) and want to match positions or bake shape key results.

- **Source / Target** — Scene objects to copy from and to.
- **Blend Factor** — Blend between target’s current positions and the transferred positions (0 = no change, 1 = full transfer).
- **Transfer to Active Shapekey** — If the target has shape keys, transfer into the **active** shape key; otherwise into the base mesh.
- **Only Selected Vertices** — Transfer only for vertex indices that are selected on the source.
- **Transfer Vertex Positions** — Runs the transfer.
- **Compare Vertex Counts** — Reports whether source and target have the same number of vertices.
- **Create Transfer ShapeKey** — Adds a new shape key on the target (e.g. “TransferKey”) so you can transfer into it.

### Axis Selection

Select or deselect vertices by which side of the global axes they lie on.

- **X / Y / Z** — Toggles for positive (+) and negative (-) sides of each axis.
- **Select Vertices** — Selects vertices on the chosen sides.
- **Deselect Vertices** — Deselects vertices on the chosen sides.

Useful for quick half-mesh selection (e.g. left/right) or cleaning up by axis.

### Center Selection

- **Axes (X, Y, Z)** — Which axes to consider as “center”.
- **Threshold** — Max distance from the origin (in the chosen axes) for a vertex to count as “center”.
- **Select Center Vertices** — Selects vertices within that distance from the center.

Handy for selecting center-line vertices (e.g. nose, spine) or verts that should stay on the symmetry plane.

### Symmetry Snap

Move vertices to match their symmetric counterpart or to the midpoint between them.

- **Mirror Axis** — Axis used for symmetry (X, Y, or Z).
- **Search Threshold** — Max distance to find a matching vertex on the opposite side.
- **Snap to Symmetry** — Moves selected vertices to the position of their symmetric pair (direction controlled in **Mirror Tools**).
- **Snap to Middle** — Moves selected vertices to the midpoint between them and their symmetric pair.
- **Check Symmetry** — Reports how symmetric the mesh is (useful after modeling or importing).

### Mirror Tools

Apply mirroring to **mesh attributes** (not geometry) on the current selection. Uses the same symmetry axis and direction as set in the addon.

- **Mirror Direction** — Positive → Negative or Negative → Positive.
- **Crease** — Mirror edge crease values.
- **Seam** — Mirror UV seam flags.
- **Sharp** — Mirror sharp edge flags.

Useful after modeling one side to get consistent edge attributes on both sides.

### Weight Collections

Organize vertex groups into **collections** and quickly inspect or edit weights on selected vertices.

- **Vertex Groups list** — All vertex groups on the object (same idea as in the Properties panel).
- **Weight Collections** — Create/remove collections and add/remove vertex groups to/from the active collection. Lets you group related bones or deformers (e.g. “Face”, “Arm.L”).
- **Groups in Collection** — In the active collection, set the **active vertex group** or remove a group from the collection.
- **Selected Vertex Weights** — For the first selected vertex (Edit or Weight Paint), shows its weights; click a value to open **Set Vertex Weight** and change it. Use **Set Active Vertex Group** (radio icon) to make that group active.

Helps keep vertex groups organized and speeds up weight tweaking on specific verts.

---

## Summary

| Section            | Purpose |
|--------------------|--------|
| **Shape Keys**     | View shape keys; create mirrored L/R shape keys. |
| **Shape Key Transfer** | Copy shape keys (and drivers) between same-topology or different-topology meshes. |
| **Vertex Transfer**    | Copy vertex positions by index (with blend and shape key support). |
| **Axis Selection**     | Select/deselect by X/Y/Z positive or negative side. |
| **Center Selection**   | Select vertices near the center (configurable axis and threshold). |
| **Symmetry Snap**      | Snap verts to symmetry or to midpoint; check symmetry. |
| **Mirror Tools**       | Mirror crease, seam, and sharp edge attributes. |
| **Weight Collections** | Organize vertex groups and edit weights on selected vertices. |
