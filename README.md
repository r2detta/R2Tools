# R2Tools

A Blender add-on that gathers shape key, vertex and weight tools into a single
sidebar tab, so the things you reach for while modeling and rigging sit in one
place instead of three.

**Where:** 3D Viewport → Sidebar (N) → **R2Tools**  
**Needs:** Blender 4.5 or newer

## Installation

1. Download this repository as a ZIP: **Code → Download ZIP**
2. Drag the ZIP into Blender, or open **Edit → Preferences → Add-ons** and pick
   **Install from Disk…** from the dropdown in the top right
3. Enable **R2Tools** in the list
4. In the 3D Viewport press **N** and open the **R2Tools** tab

To update later, install the newer ZIP the same way.

## Panels

Each tool has its own collapsible panel:

| Panel | What it is for |
| --- | --- |
| Shape Keys | Mirroring a shape key to the other side of the mesh |
| Shape Key Transfer | Copying shape keys, and their drivers, between meshes |
| Vertex Transfer | Copying vertex positions between meshes |
| Axis Selection | Selecting vertices by which side of an axis they are on |
| Center Selection | Selecting the vertices that sit on the center line |
| Symmetry Snap | Bringing a mesh back into symmetry |
| Mirror Tools | Mirroring crease, seam and sharp edges |
| Vertex Gradient | Painting a color gradient along an axis |
| Weight Collections | Grouping vertex groups and editing weights |

### Shape Keys

Lists the shape keys of the active mesh. **Create Symmetry** takes the selected
key, swaps `.L` for `.R` in its name (or the other way round) and mirrors the
shape onto that key — the usual way to complete a left/right pair of facial or
body shapes. Run it again on a pair that already exists and it simply updates
the mirrored key, keeping its driver and its position in the list.

### Shape Key Transfer

Copies shape keys from a source mesh onto the active one. Choose the source in
the panel, then a mode:

- **Full Transfer** copies the actual shapes. Both meshes need the same vertex
  count, and the panel tells you when they do not match.
- **Names Only** recreates the keys with the same names and values but no shape
  data, which is what you want when the topology differs.

**Transfer All** runs the whole list at once and **Transfer Drivers** brings
over the drivers of any keys whose names appear on both meshes. Every key in
the list also has its own button if you only need one of them. **Only Selected
Vertices** narrows a full transfer down to the part of the source you selected.

### Vertex Transfer

Copies vertex positions from one mesh onto another — handy when the same model
comes back from another application, or after a retopology that kept the vertex
order.

- **Blend Factor** eases the result in, from no change to the full transfer.
- **Transfer to Active Shapekey** writes into the active shape key instead of
  the base mesh, and **Create Transfer ShapeKey** adds a key to write into.
- **Only Selected Vertices** limits the transfer to your selection.
- **Compare Vertex Counts** tells you whether the two meshes line up at all.

### Axis Selection

Turn on the sides you are after — `+` and `-` for X, Y and Z — then **Select
Vertices** or **Deselect Vertices**. The quick way to grab one half of a mesh.

### Center Selection

Selects the vertices sitting on the center line. Choose which axes to measure
and how far from zero still counts as center, then **Select Center Vertices**.
Useful before you touch anything near a symmetry plane.

### Symmetry Snap

Repairs a mesh that has drifted out of symmetry. Set the **Mirror Axis**, and
the **Search Threshold** that decides how far away a counterpart may be, then:

- **Snap to Symmetry** moves the selected vertices onto their counterparts.
- **Snap to Middle** meets them halfway instead.
- **Check Symmetry** reports how symmetric the mesh currently is.

### Mirror Tools

Mirrors edge attributes rather than geometry, so both halves match after you
have only worked on one. Pick the direction, then apply **Crease**, **Seam** or
**Sharp** to the selection.

### Vertex Gradient

Paints a gradient into the mesh's vertex colors, black at one end of the chosen
axis and your color at the other. Set **Axis Direction** and **Color (1)**,
then **Apply Vertex Gradient**. If the mesh has no color attribute yet, one is
created for you. Works in Object and Edit mode.

### Weight Collections

Keeps a long vertex group list manageable. Gather related groups into
collections — "Face", "Arm.L", whatever suits the rig — and make any of them the
active group from there. The panel also shows the weights of the selected
vertex in Edit and Weight Paint mode; click a value to type a new one.

## License

GPL-3.0-or-later — see [LICENSE](LICENSE).
