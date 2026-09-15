# SPDX-License-Identifier: GPL-3.0-or-later
# R2Tools - ShapeR2, VertR2, WeightR2 combined

import bpy
import bmesh
import math
from mathutils import Vector
from mathutils.kdtree import KDTree
from bpy.types import Panel, Operator, PropertyGroup, UIList
from bpy.props import (
    PointerProperty,
    BoolProperty,
    FloatProperty,
    FloatVectorProperty,
    StringProperty,
    EnumProperty,
    CollectionProperty,
    IntProperty,
)


# ---------------------------------------------------------------------------
# ShapeR2 - Shape Key Transfer Properties & Operators
# ---------------------------------------------------------------------------

class ShapeKeyTransferProperties(PropertyGroup):
    def update_enabled(self, context):
        if not self.enabled:
            self.source_object = None
            self.transfer_mode = 'FULL'
            self.only_selected_vertices = False

    enabled: BoolProperty(
        name="Enable Shape Key Transfer",
        description="Enable Shape Key Transfer for this object",
        default=False,
        update=update_enabled,
    )

    source_object: PointerProperty(
        name="Source Object",
        description="Object to get shape keys from",
        type=bpy.types.Object,
    )

    transfer_mode: EnumProperty(
        name="Transfer Mode",
        description="Choose what to transfer",
        items=[
            (
                'FULL',
                "Full Transfer",
                "Transfer complete shape key data (requires same vertex count)",
            ),
            (
                'NAMES_ONLY',
                "Names Only",
                "Transfer only shape key names and values (creates empty shape keys)",
            ),
        ],
        default='FULL',
    )

    only_selected_vertices: BoolProperty(
        name="Only Selected Vertices",
        description="Transfer shape key data only for selected vertices in source object",
        default=False,
    )


class ShapeKeyItem(PropertyGroup):
    name: StringProperty(
        name="Name",
        description="Shape key name",
        default="",
    )

    is_selected: BoolProperty(
        name="Transfer",
        description="Select to transfer this shape key",
        default=True,
    )


class OBJECT_OT_TransferShapeKey(Operator):
    bl_idname = "object.transfer_shape_key"
    bl_label = "Transfer Shape Key"
    bl_description = "Transfer the selected shape key from source to target"
    bl_options = {'REGISTER', 'UNDO'}

    shape_key_name: StringProperty(
        name="Shape Key",
        description="Shape key to transfer",
        default="",
    )

    @classmethod
    def poll(cls, context):
        if context.mode != 'OBJECT':
            return False
        if not context.active_object or context.active_object.type != 'MESH':
            return False

        props = context.active_object.shape_key_transfer_props
        if not props.enabled:
            return False

        if not props.source_object or props.source_object.type != 'MESH':
            return False

        if not props.source_object.data.shape_keys:
            return False

        return True

    def execute(self, context):
        props = context.active_object.shape_key_transfer_props
        source_obj = props.source_object
        target_obj = context.active_object

        if not source_obj or not target_obj:
            self.report({'ERROR'}, "Source or target object not set")
            return {'CANCELLED'}

        if not source_obj.data.shape_keys:
            self.report({'ERROR'}, "Source object has no shape keys")
            return {'CANCELLED'}

        if self.shape_key_name not in source_obj.data.shape_keys.key_blocks:
            self.report(
                {'ERROR'},
                f"Shape key '{self.shape_key_name}' not found in source object",
            )
            return {'CANCELLED'}

        source_key = source_obj.data.shape_keys.key_blocks[self.shape_key_name]

        if not target_obj.data.shape_keys:
            target_obj.shape_key_add(name="Basis", from_mix=False)

        if self.shape_key_name in target_obj.data.shape_keys.key_blocks:
            target_key = target_obj.data.shape_keys.key_blocks[self.shape_key_name]
        else:
            target_key = target_obj.shape_key_add(
                name=self.shape_key_name, from_mix=False
            )

        if props.transfer_mode == 'FULL':
            if len(target_obj.data.vertices) != len(source_obj.data.vertices):
                self.report(
                    {'ERROR'},
                    f"Vertex count mismatch: Source has {len(source_obj.data.vertices)}, Target has {len(target_obj.data.vertices)}",
                )
                return {'CANCELLED'}

            selected_vertices = set()
            if props.only_selected_vertices:
                for i, vertex in enumerate(source_obj.data.vertices):
                    if vertex.select:
                        selected_vertices.add(i)

            for i in range(len(target_obj.data.vertices)):
                if props.only_selected_vertices and i not in selected_vertices:
                    continue

                basis_co = target_obj.data.shape_keys.key_blocks["Basis"].data[i].co
                source_co = source_key.data[i].co
                source_basis_co = (
                    source_obj.data.shape_keys.key_blocks["Basis"].data[i].co
                )

                delta = source_co - source_basis_co
                target_key.data[i].co = basis_co + delta

        elif props.transfer_mode == 'NAMES_ONLY':
            pass

        target_key.value = source_key.value

        target_obj.data.update()

        mode_text = "with full data" if props.transfer_mode == 'FULL' else "with name only"
        if props.transfer_mode == 'FULL' and props.only_selected_vertices:
            selected_count = len(selected_vertices)
            self.report(
                {'INFO'},
                f"Shape key '{self.shape_key_name}' transferred {mode_text} for {selected_count} selected vertices",
            )
        else:
            self.report(
                {'INFO'},
                f"Shape key '{self.shape_key_name}' transferred {mode_text}",
            )
        return {'FINISHED'}


class OBJECT_OT_TransferAllShapeKeys(Operator):
    bl_idname = "object.transfer_all_shape_keys"
    bl_label = "Transfer All Shape Keys"
    bl_description = "Transfer all shape keys from source to target"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        if context.mode != 'OBJECT':
            return False
        if not context.active_object or context.active_object.type != 'MESH':
            return False

        props = context.active_object.shape_key_transfer_props
        if not props.enabled:
            return False

        if not props.source_object or props.source_object.type != 'MESH':
            return False

        if not props.source_object.data.shape_keys:
            return False

        return True

    def execute(self, context):
        props = context.active_object.shape_key_transfer_props
        source_obj = props.source_object
        target_obj = context.active_object

        if not source_obj or not target_obj:
            self.report({'ERROR'}, "Source or target object not set")
            return {'CANCELLED'}

        if not source_obj.data.shape_keys:
            self.report({'ERROR'}, "Source object has no shape keys")
            return {'CANCELLED'}

        if props.transfer_mode == 'FULL':
            if len(target_obj.data.vertices) != len(source_obj.data.vertices):
                self.report(
                    {'ERROR'},
                    f"Vertex count mismatch: Source has {len(source_obj.data.vertices)}, Target has {len(target_obj.data.vertices)}",
                )
                return {'CANCELLED'}

        if not target_obj.data.shape_keys:
            target_obj.shape_key_add(name="Basis", from_mix=False)

        transferred = 0
        selected_vertices = set()

        for source_key in source_obj.data.shape_keys.key_blocks:
            if source_key.name == "Basis":
                continue

            if source_key.name in target_obj.data.shape_keys.key_blocks:
                target_key = target_obj.data.shape_keys.key_blocks[source_key.name]
            else:
                target_key = target_obj.shape_key_add(
                    name=source_key.name, from_mix=False
                )

            if props.transfer_mode == 'FULL':
                if props.only_selected_vertices:
                    selected_vertices = set()
                    for i, vertex in enumerate(source_obj.data.vertices):
                        if vertex.select:
                            selected_vertices.add(i)

                for i in range(len(target_obj.data.vertices)):
                    if props.only_selected_vertices and i not in selected_vertices:
                        continue

                    basis_co = target_obj.data.shape_keys.key_blocks["Basis"].data[i].co
                    source_co = source_key.data[i].co
                    source_basis_co = (
                        source_obj.data.shape_keys.key_blocks["Basis"].data[i].co
                    )

                    delta = source_co - source_basis_co
                    target_key.data[i].co = basis_co + delta

            elif props.transfer_mode == 'NAMES_ONLY':
                pass

            target_key.value = source_key.value
            transferred += 1

        target_obj.data.update()

        mode_text = "with full data" if props.transfer_mode == 'FULL' else "with names only"
        if props.transfer_mode == 'FULL' and props.only_selected_vertices:
            selected_count = len(selected_vertices)
            self.report(
                {'INFO'},
                f"Transferred {transferred} shape keys {mode_text} for {selected_count} selected vertices",
            )
        else:
            self.report(
                {'INFO'}, f"Transferred {transferred} shape keys {mode_text}"
            )
        return {'FINISHED'}


class OBJECT_OT_TransferDrivers(Operator):
    bl_idname = "object.transfer_drivers"
    bl_label = "Transfer Drivers"
    bl_description = "Transfer shape key drivers from source to target (only for matching shape keys)"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        if context.mode != 'OBJECT':
            return False
        if not context.active_object or context.active_object.type != 'MESH':
            return False

        props = context.active_object.shape_key_transfer_props
        if not props.enabled:
            return False

        if not props.source_object or props.source_object.type != 'MESH':
            return False

        if not props.source_object.data.shape_keys:
            return False

        return True

    def execute(self, context):
        props = context.active_object.shape_key_transfer_props
        source_obj = props.source_object
        target_obj = context.active_object

        if not source_obj or not target_obj:
            self.report({'ERROR'}, "Source or target object not set")
            return {'CANCELLED'}

        if not source_obj.data.shape_keys:
            self.report({'ERROR'}, "Source object has no shape keys")
            return {'CANCELLED'}

        if not target_obj.data.shape_keys:
            self.report({'ERROR'}, "Target object has no shape keys")
            return {'CANCELLED'}

        source_shape_keys = {
            key.name
            for key in source_obj.data.shape_keys.key_blocks
            if key.name != "Basis"
        }
        target_shape_keys = {
            key.name
            for key in target_obj.data.shape_keys.key_blocks
            if key.name != "Basis"
        }

        matching_shape_keys = source_shape_keys.intersection(target_shape_keys)

        if not matching_shape_keys:
            self.report(
                {'ERROR'},
                "No matching shape keys found between source and target objects",
            )
            return {'CANCELLED'}

        transferred_drivers = 0

        for shape_key_name in matching_shape_keys:
            source_key = source_obj.data.shape_keys.key_blocks[shape_key_name]
            target_key = target_obj.data.shape_keys.key_blocks[shape_key_name]

            source_drivers = []
            if (
                source_obj.data.shape_keys.animation_data
                and source_obj.data.shape_keys.animation_data.drivers
            ):
                for driver in source_obj.data.shape_keys.animation_data.drivers:
                    if driver.data_path == f'key_blocks["{shape_key_name}"].value':
                        source_drivers.append(driver)

            if source_drivers:
                if target_obj.data.shape_keys.animation_data:
                    for driver in target_obj.data.shape_keys.animation_data.drivers[:]:
                        if driver.data_path == f'key_blocks["{shape_key_name}"].value':
                            target_obj.data.shape_keys.animation_data.drivers.remove(
                                driver
                            )

                for source_driver in source_drivers:
                    target_driver = target_obj.data.shape_keys.driver_add(
                        f'key_blocks["{shape_key_name}"].value'
                    ).driver

                    target_driver.type = source_driver.driver.type
                    target_driver.expression = source_driver.driver.expression

                    for source_var in source_driver.driver.variables:
                        target_var = target_driver.variables.new()
                        target_var.name = source_var.name
                        target_var.type = source_var.type

                        for i, source_target in enumerate(source_var.targets):
                            if i < len(target_var.targets):
                                target_target = target_var.targets[i]
                                try:
                                    target_target.id = source_target.id
                                except Exception:
                                    pass
                                try:
                                    target_target.bone_target = source_target.bone_target
                                except Exception:
                                    pass
                                try:
                                    target_target.data_path = source_target.data_path
                                except Exception:
                                    pass
                                try:
                                    target_target.transform_type = (
                                        source_target.transform_type
                                    )
                                except Exception:
                                    pass
                                try:
                                    target_target.transform_space = (
                                        source_target.transform_space
                                    )
                                except Exception:
                                    pass

                    transferred_drivers += 1

        if transferred_drivers > 0:
            self.report(
                {'INFO'},
                f"Transferred {transferred_drivers} drivers for {len(matching_shape_keys)} matching shape keys",
            )
        else:
            self.report({'INFO'}, "No drivers found to transfer")

        return {'FINISHED'}


def _shape_key_value_path(name):
    return f'key_blocks["{name}"].value'


def _dump_rna_properties(source, skip=()):
    """Snapshot the writable RNA properties of a struct as plain values.

    The values are copied out eagerly because the struct they came from is
    freed once the shape key is removed.
    """
    values = {}
    for prop in source.bl_rna.properties:
        if prop.is_readonly or prop.identifier in skip or prop.identifier == "rna_type":
            continue
        try:
            value = getattr(source, prop.identifier)
        except Exception:
            continue
        if prop.type == 'FLOAT' and getattr(prop, "array_length", 0) > 1:
            value = tuple(value)
        values[prop.identifier] = value
    return values


def _load_rna_properties(target, values):
    for identifier, value in values.items():
        try:
            setattr(target, identifier, value)
        except Exception:
            pass


def _serialize_driver(fcurve):
    """Snapshot a driver F-Curve so it can be rebuilt after the key is removed."""
    driver = fcurve.driver
    data = {
        "extrapolation": fcurve.extrapolation,
        "mute": fcurve.mute,
        "lock": fcurve.lock,
        "hide": fcurve.hide,
        "type": driver.type,
        "expression": driver.expression,
        "use_self": getattr(driver, "use_self", False),
        "variables": [],
        "keyframes": [],
        "modifiers": [],
    }

    for var in driver.variables:
        var_data = {"name": var.name, "type": var.type, "targets": []}
        for target in var.targets:
            var_data["targets"].append({
                "id_type": getattr(target, "id_type", None),
                "id": target.id,
                "bone_target": target.bone_target,
                "data_path": target.data_path,
                "transform_type": target.transform_type,
                "transform_space": target.transform_space,
                "rotation_mode": getattr(target, "rotation_mode", None),
            })
        data["variables"].append(var_data)

    for kp in fcurve.keyframe_points:
        data["keyframes"].append({
            "co": tuple(kp.co),
            "handle_left": tuple(kp.handle_left),
            "handle_right": tuple(kp.handle_right),
            "handle_left_type": kp.handle_left_type,
            "handle_right_type": kp.handle_right_type,
            "interpolation": kp.interpolation,
            "easing": kp.easing,
        })

    for mod in fcurve.modifiers:
        data["modifiers"].append((mod.type, _dump_rna_properties(mod, skip=("type",))))

    return data


def _capture_shape_key_driver(shape_keys, name):
    """Return the serialized driver of a shape key value, or None."""
    anim = shape_keys.animation_data
    if not anim:
        return None
    path = _shape_key_value_path(name)
    for fcurve in anim.drivers:
        if fcurve.data_path == path:
            return _serialize_driver(fcurve)
    return None


def _remove_shape_key_drivers(shape_keys, name):
    anim = shape_keys.animation_data
    if not anim:
        return
    path = _shape_key_value_path(name)
    for fcurve in list(anim.drivers):
        if fcurve.data_path == path:
            try:
                anim.drivers.remove(fcurve)
            except Exception:
                pass


def _apply_shape_key_driver(shape_keys, name, data):
    """Rebuild a driver captured by _capture_shape_key_driver on a shape key."""
    if not data:
        return False

    _remove_shape_key_drivers(shape_keys, name)

    try:
        fcurve = shape_keys.driver_add(_shape_key_value_path(name))
    except Exception:
        return False

    driver = fcurve.driver
    driver.type = data["type"]

    # Drivers start out with one auto-generated variable in some Blender builds.
    for var in list(driver.variables):
        driver.variables.remove(var)

    for var_data in data["variables"]:
        var = driver.variables.new()
        var.type = var_data["type"]
        var.name = var_data["name"]
        for i, target_data in enumerate(var_data["targets"]):
            if i >= len(var.targets):
                break
            target = var.targets[i]
            # id_type must be set before id, otherwise the pointer is rejected.
            for attr in ("id_type", "id", "bone_target", "data_path",
                         "transform_type", "transform_space", "rotation_mode"):
                value = target_data.get(attr)
                if value is None:
                    continue
                try:
                    setattr(target, attr, value)
                except Exception:
                    pass

    # The expression is assigned after the variables so it resolves immediately.
    driver.expression = data["expression"]
    try:
        driver.use_self = data["use_self"]
    except Exception:
        pass

    for mod in list(fcurve.modifiers):
        fcurve.modifiers.remove(mod)
    for mod_type, mod_values in data["modifiers"]:
        try:
            new_mod = fcurve.modifiers.new(type=mod_type)
        except Exception:
            continue
        _load_rna_properties(new_mod, mod_values)

    for kp_data in data["keyframes"]:
        kp = fcurve.keyframe_points.insert(kp_data["co"][0], kp_data["co"][1])
        kp.handle_left = kp_data["handle_left"]
        kp.handle_right = kp_data["handle_right"]
        kp.handle_left_type = kp_data["handle_left_type"]
        kp.handle_right_type = kp_data["handle_right_type"]
        kp.interpolation = kp_data["interpolation"]
        kp.easing = kp_data["easing"]

    fcurve.extrapolation = data["extrapolation"]
    fcurve.mute = data["mute"]
    fcurve.lock = data["lock"]
    fcurve.hide = data["hide"]
    fcurve.update()
    return True


class SHAPER2_OT_CreateSymmetry(bpy.types.Operator):
    bl_idname = "shaper2.create_symmetry"
    bl_label = "Create Symmetry"
    bl_description = "Duplicates the selected shape key, renames it (.L -> .R or .R -> .L), and mirrors it"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        if context.mode != 'OBJECT':
            return False
        obj = context.object
        return obj and obj.type == 'MESH' and obj.active_shape_key

    def execute(self, context):
        obj = context.object
        shape_keys = obj.data.shape_keys
        active_key = obj.active_shape_key

        if not active_key:
            self.report({'WARNING'}, "No active shape key")
            return {'CANCELLED'}

        name = active_key.name

        # Determine new name
        new_name = None
        if name.endswith(".L"):
            new_name = name[:-2] + ".R"
        elif name.endswith(".R"):
            new_name = name[:-2] + ".L"
        elif ".L" in name:
            new_name = name.replace(".L", ".R")
        elif ".R" in name:
            new_name = name.replace(".R", ".L")
        else:
            self.report({'WARNING'}, "Selected shape key does not contain .L or .R")
            return {'CANCELLED'}

        # An existing target key is overwritten in place instead of being
        # removed and re-added: that keeps its slot in the list, its settings
        # and its driver untouched, and leaves every other key where it is.
        target_key = shape_keys.key_blocks.get(new_name)
        existed = target_key is not None

        # The driver is snapshotted purely as a safety net, so it can be put
        # back if anything downstream drops it.
        old_driver = _capture_shape_key_driver(shape_keys, new_name) if existed else None

        if not existed:
            target_key = obj.shape_key_add(name=new_name, from_mix=False)

        # Copy coordinates from the source key to the target key
        for i, pt in enumerate(active_key.data):
            target_key.data[i].co = pt.co.copy()

        # Set the target key as the active one to perform the mirror operation
        previous_index = obj.active_shape_key_index
        obj.active_shape_key_index = shape_keys.key_blocks.find(target_key.name)

        # Mirror the shape key (requires the object to be in OBJECT mode)
        if bpy.context.object.mode != 'OBJECT':
            bpy.ops.object.mode_set(mode='OBJECT')

        if bpy.ops.object.shape_key_mirror.poll():
            bpy.ops.object.shape_key_mirror(use_topology=False)
        else:
            obj.active_shape_key_index = previous_index
            self.report({'WARNING'}, "Could not mirror shape key. Make sure geometry supports mirroring.")
            return {'CANCELLED'}

        message = f"Created symmetry: {name} -> {target_key.name}"
        if old_driver and not _capture_shape_key_driver(shape_keys, new_name):
            if _apply_shape_key_driver(shape_keys, new_name, old_driver):
                message += " (driver restored)"
            else:
                message += " - driver could not be restored"
                self.report({'WARNING'}, message)
                return {'FINISHED'}
        elif existed:
            message += " (updated in place)"

        self.report({'INFO'}, message)
        return {'FINISHED'}


# ---------------------------------------------------------------------------
# ShapeR2 - Vertex Position Transfer
# ---------------------------------------------------------------------------

class VertexTransferProperties(bpy.types.PropertyGroup):
    source_object: PointerProperty(
        name="Source Object",
        description="Object to transfer vertex positions from",
        type=bpy.types.Object,
        poll=lambda self, obj: obj and obj.type == 'MESH'
    )

    target_object: PointerProperty(
        name="Target Object",
        description="Object to transfer vertex positions to",
        type=bpy.types.Object,
        poll=lambda self, obj: obj and obj.type == 'MESH'
    )

    blend_factor: FloatProperty(
        name="Blend Factor",
        description="Blend factor between original and transferred positions",
        default=1.0,
        min=0.0,
        max=1.0,
    )

    transfer_to_active_shapekey: BoolProperty(
        name="Transfer to Active Shapekey",
        description="Transfer to active shapekey if target has shapekeys",
        default=True,
    )

    only_selected_vertices: BoolProperty(
        name="Only Selected Vertices",
        description="Only transfer positions for selected vertices",
        default=False,
    )


class MESH_OT_transfer_vertex_positions(bpy.types.Operator):
    """Transfer vertex positions from source to target based on vertex indices"""
    bl_idname = "mesh.transfer_vertex_positions"
    bl_label = "Transfer Vertex Positions"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.mode in {'OBJECT', 'EDIT_MESH'}

    def get_final_vertex_positions(self, obj):
        mesh = obj.data

        if not obj.data.shape_keys:
            return [v.co.copy() for v in mesh.vertices]

        basis = obj.data.shape_keys.key_blocks[0]

        final_positions = [basis.data[i].co.copy() for i in range(len(mesh.vertices))]

        for kb in obj.data.shape_keys.key_blocks[1:]:
            if kb.value > 0:
                for i in range(len(mesh.vertices)):
                    offset = kb.data[i].co - basis.data[i].co
                    final_positions[i] += offset * kb.value

        return final_positions

    def execute(self, context):
        scene = context.scene
        vertex_transfer_props = scene.vertex_transfer_props

        source_obj = vertex_transfer_props.source_object
        target_obj = vertex_transfer_props.target_object

        if not source_obj or not target_obj:
            self.report({'ERROR'}, "Source and target objects must be selected!")
            return {'CANCELLED'}

        if source_obj.type != 'MESH' or target_obj.type != 'MESH':
            self.report({'ERROR'}, "Both source and target must be mesh objects!")
            return {'CANCELLED'}

        if source_obj.hide_viewport:
            self.report({'WARNING'}, "Source object is hidden in viewport, but transfer will still work.")

        if target_obj.hide_viewport:
            self.report({'WARNING'}, "Target object is hidden in viewport, but transfer will still work.")

        blend_factor = vertex_transfer_props.blend_factor
        transfer_to_active_shapekey = vertex_transfer_props.transfer_to_active_shapekey
        only_selected_vertices = vertex_transfer_props.only_selected_vertices

        selected_vertices = set()
        if only_selected_vertices:
            source_was_hidden = source_obj.hide_viewport

            try:
                bm = bmesh.new()
                bm.from_mesh(source_obj.data)
                bm.verts.ensure_lookup_table()
                selected_vertices = {v.index for v in bm.verts if v.select}
                bm.free()

                if not selected_vertices and not source_was_hidden:
                    original_active = context.view_layer.objects.active
                    original_mode = context.mode

                    context.view_layer.objects.active = source_obj

                    if context.mode != 'EDIT_MESH':
                        bpy.ops.object.mode_set(mode='EDIT')

                    try:
                        bm = bmesh.from_edit_mesh(source_obj.data)
                        bm.verts.ensure_lookup_table()
                        selected_vertices = {v.index for v in bm.verts if v.select}
                        bm.free()
                    except Exception as e:
                        self.report({'WARNING'}, f"Could not read selected vertices: {str(e)}")
                        selected_vertices = set()

                    context.view_layer.objects.active = original_active
                    if original_mode != 'EDIT_MESH':
                        bpy.ops.object.mode_set(mode=original_mode)
                elif source_was_hidden:
                    self.report({'WARNING'}, "Source object is hidden. Cannot read selected vertices in edit mode.")
                    return {'CANCELLED'}

            except Exception as e:
                self.report({'ERROR'}, f"Error reading selected vertices: {str(e)}")
                return {'CANCELLED'}

            if not selected_vertices:
                self.report({'WARNING'}, "No vertices selected in source object!")
                return {'CANCELLED'}

            self.report({'INFO'}, f"Found {len(selected_vertices)} selected vertices in source object.")

        original_active = context.view_layer.objects.active
        original_mode = context.mode

        context.view_layer.objects.active = target_obj

        if original_mode == 'EDIT_MESH':
            bpy.ops.object.mode_set(mode='OBJECT')

        try:
            source_positions = self.get_final_vertex_positions(source_obj)

            target_mesh = target_obj.data
            if len(source_positions) > len(target_mesh.vertices):
                self.report({'WARNING'}, f"Source has more vertices ({len(source_positions)}) than target ({len(target_mesh.vertices)})")

            successful_transfers = 0

            if target_obj.data.shape_keys and transfer_to_active_shapekey:
                active_key_index = target_obj.active_shape_key_index
                if active_key_index >= 0:
                    active_key = target_obj.data.shape_keys.key_blocks[active_key_index]

                    for i, v in enumerate(active_key.data):
                        if i < len(source_positions):
                            if not only_selected_vertices or i in selected_vertices:
                                world_co = source_obj.matrix_world @ source_positions[i]
                                local_co = target_obj.matrix_world.inverted() @ world_co

                                if blend_factor < 1.0:
                                    blended_co = v.co.lerp(local_co, blend_factor)
                                    v.co = blended_co
                                else:
                                    v.co = local_co

                                successful_transfers += 1

                    if only_selected_vertices:
                        self.report({'INFO'}, f"Transferred {len(selected_vertices)} selected vertices to shapekey '{active_key.name}'.")
                    else:
                        self.report({'INFO'}, f"Transferred to shapekey '{active_key.name}': {successful_transfers} vertices.")
                else:
                    self.report({'WARNING'}, "No active shapekey found on target, transferring to base mesh.")
                    self.transfer_to_base_mesh(target_obj, source_obj, source_positions, selected_vertices, blend_factor, only_selected_vertices)
            else:
                self.transfer_to_base_mesh(target_obj, source_obj, source_positions, selected_vertices, blend_factor, only_selected_vertices)

            target_mesh.update()

            for area in context.screen.areas:
                if area.type == 'VIEW_3D':
                    area.tag_redraw()

            return {'FINISHED'}

        except Exception as e:
            self.report({'ERROR'}, f"Error: {str(e)}")
            return {'CANCELLED'}

        finally:
            context.view_layer.objects.active = original_active
            if original_mode == 'EDIT_MESH':
                bpy.ops.object.mode_set(mode='EDIT')

    def transfer_to_base_mesh(self, target_obj, source_obj, source_positions, selected_vertices, blend_factor, only_selected_vertices):
        target_mesh = target_obj.data
        successful_transfers = 0

        for i, v in enumerate(target_mesh.vertices):
            if i < len(source_positions):
                if not only_selected_vertices or i in selected_vertices:
                    world_co = source_obj.matrix_world @ source_positions[i]
                    local_co = target_obj.matrix_world.inverted() @ world_co

                    if blend_factor < 1.0:
                        blended_co = v.co.lerp(local_co, blend_factor)
                        v.co = blended_co
                    else:
                        v.co = local_co

                    successful_transfers += 1

        if only_selected_vertices:
            self.report({'INFO'}, f"Transferred {len(selected_vertices)} selected vertices to base mesh.")
        else:
            self.report({'INFO'}, f"Transferred to base mesh: {successful_transfers} vertices.")


class MESH_OT_check_vertex_counts(bpy.types.Operator):
    """Check vertex count compatibility between source and target objects"""
    bl_idname = "mesh.check_vertex_counts"
    bl_label = "Compare Vertex Counts"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.mode in {'OBJECT', 'EDIT_MESH'}

    def execute(self, context):
        scene = context.scene
        vertex_transfer_props = scene.vertex_transfer_props

        source_obj = vertex_transfer_props.source_object
        target_obj = vertex_transfer_props.target_object

        if not source_obj or not target_obj:
            self.report({'ERROR'}, "Source and target objects must be selected!")
            return {'CANCELLED'}

        if source_obj.type != 'MESH' or target_obj.type != 'MESH':
            self.report({'ERROR'}, "Both source and target must be mesh objects!")
            return {'CANCELLED'}

        source_count = len(source_obj.data.vertices)
        target_count = len(target_obj.data.vertices)

        if source_count == target_count:
            self.report({'INFO'}, f"Vertex counts match: {source_count}")
        else:
            self.report({'WARNING'}, f"Vertex counts differ: Source: {source_count}, Target: {target_count}")

            if source_count > target_count:
                self.report({'WARNING'}, f"Source has {source_count - target_count} more vertices than target")
            else:
                self.report({'WARNING'}, f"Target has {target_count - source_count} more vertices than source")

        return {'FINISHED'}


class MESH_OT_create_transfer_shapekey(bpy.types.Operator):
    """Create a new shapekey on target if needed"""
    bl_idname = "mesh.create_transfer_shapekey"
    bl_label = "Create Transfer ShapeKey"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.mode in {'OBJECT', 'EDIT_MESH'}

    shapekey_name: bpy.props.StringProperty(
        name="ShapeKey Name",
        description="Name for the new shapekey",
        default="TransferKey"
    )

    def execute(self, context):
        scene = context.scene
        vertex_transfer_props = scene.vertex_transfer_props
        target_obj = vertex_transfer_props.target_object

        if not target_obj:
            self.report({'ERROR'}, "Target object must be selected!")
            return {'CANCELLED'}

        if target_obj.type != 'MESH':
            self.report({'ERROR'}, "Target must be a mesh object!")
            return {'CANCELLED'}

        original_active = context.view_layer.objects.active
        original_mode = context.mode

        context.view_layer.objects.active = target_obj

        if original_mode == 'EDIT_MESH':
            bpy.ops.object.mode_set(mode='OBJECT')

        try:
            if not target_obj.data.shape_keys:
                target_obj.shape_key_add(name='Basis')

            target_obj.shape_key_add(name=self.shapekey_name)
            target_obj.active_shape_key_index = len(target_obj.data.shape_keys.key_blocks) - 1

            self.report({'INFO'}, f"Created new shapekey: {self.shapekey_name}")
            return {'FINISHED'}

        except Exception as e:
            self.report({'ERROR'}, f"Error: {str(e)}")
            return {'CANCELLED'}

        finally:
            context.view_layer.objects.active = original_active
            if original_mode == 'EDIT_MESH':
                bpy.ops.object.mode_set(mode='EDIT')


# ---------------------------------------------------------------------------
# VertR2 - Axis Select Properties & Operators
# ---------------------------------------------------------------------------

class AxisSelectProperties(bpy.types.PropertyGroup):
    x_pos: bpy.props.BoolProperty(name="X+", default=False)
    x_neg: bpy.props.BoolProperty(name="X-", default=False)
    y_pos: bpy.props.BoolProperty(name="Y+", default=False)
    y_neg: bpy.props.BoolProperty(name="Y-", default=False)
    z_pos: bpy.props.BoolProperty(name="Z+", default=False)
    z_neg: bpy.props.BoolProperty(name="Z-", default=False)

    use_x: bpy.props.BoolProperty(name="X", default=True)
    use_y: bpy.props.BoolProperty(name="Y", default=True)
    use_z: bpy.props.BoolProperty(name="Z", default=True)
    center_threshold: bpy.props.FloatProperty(
        name="Threshold (m)",
        description="Distance from center in meters",
        default=0.01,
        min=0.00001,
        soft_max=1.0,
        subtype='DISTANCE',
        unit='LENGTH'
    )

    sym_axis: bpy.props.EnumProperty(
        name="Symmetry Axis",
        items=[
            ('X', "X", "X Axis"),
            ('Y', "Y", "Y Axis"),
            ('Z', "Z", "Z Axis"),
        ],
        default='X',
        description="Axis for symmetry searching"
    )
    sym_threshold: bpy.props.FloatProperty(
        name="Search Threshold (m)",
        description="Distance to search for matching vertices",
        default=0.05,
        min=0.00001,
        soft_max=1.0,
        subtype='DISTANCE',
        unit='LENGTH'
    )

    mirror_direction: bpy.props.EnumProperty(
        name="Mirror Direction",
        items=[
            ('POS_TO_NEG', "+ to -", "Positive to Negative"),
            ('NEG_TO_POS', "- to +", "Negative to Positive"),
        ],
        default='POS_TO_NEG',
        description="Direction to copy edge values if nothing is selected"
    )


class OBJECT_OT_SelectAxisVertices(bpy.types.Operator):
    bl_idname = "object.select_axis_vertices"
    bl_label = "Select Vertices by Axis"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.mode == 'EDIT_MESH' and context.edit_object is not None

    def execute(self, context):
        scene = context.scene
        props = scene.axis_select_props
        obj = context.edit_object

        if not obj:
            self.report({'ERROR'}, "No object in edit mode!")
            return {'CANCELLED'}

        mesh = obj.data
        bm = bmesh.from_edit_mesh(mesh)

        if not any([props.x_pos, props.x_neg, props.y_pos, props.y_neg, props.z_pos, props.z_neg]):
            self.report({'WARNING'}, "No axis selected!")
            return {'CANCELLED'}

        for v in bm.verts:
            world_co = obj.matrix_world @ v.co
            select = True

            if props.x_pos and world_co.x <= 0:
                select = False
            if props.x_neg and world_co.x >= 0:
                select = False
            if props.y_pos and world_co.y <= 0:
                select = False
            if props.y_neg and world_co.y >= 0:
                select = False
            if props.z_pos and world_co.z <= 0:
                select = False
            if props.z_neg and world_co.z >= 0:
                select = False

            v.select = select

        bmesh.update_edit_mesh(mesh)
        return {'FINISHED'}


class OBJECT_OT_DeselectAxisVertices(bpy.types.Operator):
    bl_idname = "object.deselect_axis_vertices"
    bl_label = "Deselect Vertices by Axis"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.mode == 'EDIT_MESH' and context.edit_object is not None

    def execute(self, context):
        scene = context.scene
        props = scene.axis_select_props
        obj = context.edit_object

        if not obj:
            self.report({'ERROR'}, "No object in edit mode!")
            return {'CANCELLED'}

        mesh = obj.data
        bm = bmesh.from_edit_mesh(mesh)

        if not any([props.x_pos, props.x_neg, props.y_pos, props.y_neg, props.z_pos, props.z_neg]):
            self.report({'WARNING'}, "No axis selected!")
            return {'CANCELLED'}

        for v in bm.verts:
            if not v.select:
                continue
            world_co = obj.matrix_world @ v.co
            should_deselect = True

            if props.x_pos and world_co.x <= 0:
                should_deselect = False
            if props.x_neg and world_co.x >= 0:
                should_deselect = False
            if props.y_pos and world_co.y <= 0:
                should_deselect = False
            if props.y_neg and world_co.y >= 0:
                should_deselect = False
            if props.z_pos and world_co.z <= 0:
                should_deselect = False
            if props.z_neg and world_co.z >= 0:
                should_deselect = False

            if should_deselect:
                v.select = False

        bmesh.update_edit_mesh(mesh)
        return {'FINISHED'}


class OBJECT_OT_SelectCenterVertices(bpy.types.Operator):
    bl_idname = "object.select_center_vertices"
    bl_label = "Select Center Vertices"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.mode == 'EDIT_MESH' and context.edit_object is not None

    def execute(self, context):
        scene = context.scene
        props = scene.axis_select_props
        obj = context.edit_object

        if not obj:
            self.report({'ERROR'}, "No object in edit mode!")
            return {'CANCELLED'}

        mesh = obj.data
        bm = bmesh.from_edit_mesh(mesh)

        if not any([props.use_x, props.use_y, props.use_z]):
            self.report({'WARNING'}, "No axis selected for center threshold!")
            return {'CANCELLED'}

        threshold = props.center_threshold

        for v in bm.verts:
            world_co = obj.matrix_world @ v.co
            select = True

            if props.use_x and abs(world_co.x) > threshold:
                select = False
            if props.use_y and abs(world_co.y) > threshold:
                select = False
            if props.use_z and abs(world_co.z) > threshold:
                select = False

            v.select = select

        bmesh.update_edit_mesh(mesh)
        return {'FINISHED'}


class OBJECT_OT_SnapToSymmetry(bpy.types.Operator):
    bl_idname = "object.snap_to_symmetry"
    bl_label = "Snap to Symmetry"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.mode == 'EDIT_MESH' and context.edit_object is not None

    def execute(self, context):
        scene = context.scene
        props = scene.axis_select_props
        obj = context.edit_object

        if not obj:
            self.report({'ERROR'}, "No object in edit mode!")
            return {'CANCELLED'}

        mesh = obj.data
        bm = bmesh.from_edit_mesh(mesh)

        all_verts = [v for v in bm.verts]
        selected_verts = [v for v in bm.verts if v.select]

        if not selected_verts:
            self.report({'WARNING'}, "No vertices selected!")
            return {'CANCELLED'}

        axis_idx = {'X': 0, 'Y': 1, 'Z': 2}[props.sym_axis]
        axis_name = props.sym_axis
        threshold = props.sym_threshold

        matched_count = 0
        unmatched_count = 0

        for sel_vert in selected_verts:
            sel_world_co = obj.matrix_world @ sel_vert.co

            mirrored_co = sel_world_co.copy()
            mirrored_co[axis_idx] *= -1

            closest_vert = None
            min_distance = float('inf')

            for other_vert in all_verts:
                if other_vert == sel_vert or other_vert.select:
                    continue

                other_world_co = obj.matrix_world @ other_vert.co

                if (sel_world_co[axis_idx] * other_world_co[axis_idx]) >= 0:
                    continue

                total_distance = 0
                for i in range(3):
                    diff = abs(mirrored_co[i] - other_world_co[i])
                    if diff > threshold:
                        total_distance = float('inf')
                        break
                    total_distance += diff * diff

                if total_distance < float('inf'):
                    distance = math.sqrt(total_distance)
                    if distance < min_distance:
                        min_distance = distance
                        closest_vert = other_vert

            if closest_vert:
                other_world_co = obj.matrix_world @ closest_vert.co

                new_co = list(other_world_co)
                new_co[axis_idx] = -other_world_co[axis_idx]

                new_local_co = obj.matrix_world.inverted() @ Vector(new_co)
                sel_vert.co = new_local_co
                matched_count += 1
            else:
                unmatched_count += 1

        bmesh.update_edit_mesh(mesh)

        self.report({'INFO'}, f"Snapped {matched_count} vertices. {unmatched_count} vertices had no match within threshold.")
        return {'FINISHED'}


class OBJECT_OT_CheckSymmetry(bpy.types.Operator):
    bl_idname = "object.check_symmetry"
    bl_label = "Check Symmetry"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.mode == 'EDIT_MESH' and context.edit_object is not None

    def execute(self, context):
        scene = context.scene
        props = scene.axis_select_props
        obj = context.edit_object

        if not obj:
            self.report({'ERROR'}, "No object in edit mode!")
            return {'CANCELLED'}

        mesh = obj.data
        bm = bmesh.from_edit_mesh(mesh)
        bm.verts.ensure_lookup_table()

        axis_idx = {'X': 0, 'Y': 1, 'Z': 2}[props.sym_axis]
        threshold = 0.00001

        for v in bm.verts:
            v.select = False
        bm.select_flush(False)

        n = len(bm.verts)

        local_x = [0.0] * n
        local_y = [0.0] * n
        local_z = [0.0] * n

        kd = KDTree(n)
        for i in range(n):
            co = bm.verts[i].co
            local_x[i] = co.x
            local_y[i] = co.y
            local_z[i] = co.z
            kd.insert(co, i)
        kd.balance()

        axis_arr = (local_x, local_y, local_z)[axis_idx]

        asymmetric_indices = []

        for i in range(n):
            ax_val = axis_arr[i]

            if abs(ax_val) <= 0.00001:
                continue

            mx = local_x[i]
            my = local_y[i]
            mz = local_z[i]
            if axis_idx == 0:
                mx = -mx
            elif axis_idx == 1:
                my = -my
            else:
                mz = -mz

            _co, _idx, dist = kd.find(Vector((mx, my, mz)))
            if dist is None or dist >= threshold:
                asymmetric_indices.append(i)

        if asymmetric_indices:
            for i in asymmetric_indices:
                bm.verts[i].select = True
            bmesh.update_edit_mesh(mesh)
            count = len(asymmetric_indices)
            self.report({'WARNING'}, f"Asymmetric vertices found: {count} vertex(es) selected. (threshold: {threshold})")
        else:
            bmesh.update_edit_mesh(mesh)
            self.report({'INFO'}, f"Model is fully symmetric on the {props.sym_axis} axis. (threshold: {threshold})")

        return {'FINISHED'}


class OBJECT_OT_SnapToMiddle(bpy.types.Operator):
    bl_idname = "object.snap_to_middle"
    bl_label = "Snap to Middle"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.mode == 'EDIT_MESH' and context.edit_object is not None

    def execute(self, context):
        scene = context.scene
        props = scene.axis_select_props
        obj = context.edit_object

        if not obj:
            self.report({'ERROR'}, "No object in edit mode!")
            return {'CANCELLED'}

        mesh = obj.data
        bm = bmesh.from_edit_mesh(mesh)

        selected_verts = [v for v in bm.verts if v.select]

        if not selected_verts:
            self.report({'WARNING'}, "No vertices selected!")
            return {'CANCELLED'}

        axis_idx = {'X': 0, 'Y': 1, 'Z': 2}[props.sym_axis]
        snapped_count = 0

        for vert in selected_verts:
            world_co = obj.matrix_world @ vert.co

            new_world_co = world_co.copy()
            new_world_co[axis_idx] = 0.0

            new_local_co = obj.matrix_world.inverted() @ Vector(new_world_co)
            vert.co = new_local_co
            snapped_count += 1

        bmesh.update_edit_mesh(mesh)

        self.report({'INFO'}, f"Snapped {snapped_count} vertices to middle (axis {props.sym_axis}).")
        return {'FINISHED'}


def mirror_edge_value(context, value_type):
    scene = context.scene
    props = scene.axis_select_props
    obj = context.edit_object

    if not obj:
        return 'CANCELLED'

    mesh = obj.data
    bm = bmesh.from_edit_mesh(mesh)

    n = len(bm.verts)
    kd = KDTree(n)
    for i in range(n):
        kd.insert(bm.verts[i].co, i)
    kd.balance()

    axis_idx = {'X': 0, 'Y': 1, 'Z': 2}[props.sym_axis]
    threshold = props.sym_threshold

    selected_edges = [e for e in bm.edges if e.select]

    source_edges = []
    if selected_edges:
        source_edges = selected_edges
    else:
        for e in bm.edges:
            co1 = e.verts[0].co[axis_idx]
            co2 = e.verts[1].co[axis_idx]
            center = (co1 + co2) / 2.0
            if props.mirror_direction == 'POS_TO_NEG' and center >= -0.0001:
                source_edges.append(e)
            elif props.mirror_direction == 'NEG_TO_POS' and center <= 0.0001:
                source_edges.append(e)

    if value_type == 'CREASE':
        layer = bm.edges.layers.float.get('crease_edge')
        if layer is None:
            layer = bm.edges.layers.float.new('crease_edge')

    matched_count = 0

    for e in source_edges:
        v1, v2 = e.verts

        mv1_co = v1.co.copy()
        mv1_co[axis_idx] = -mv1_co[axis_idx]

        mv2_co = v2.co.copy()
        mv2_co[axis_idx] = -mv2_co[axis_idx]

        co_1, idx_1, dist_1 = kd.find(mv1_co)
        if dist_1 is None or dist_1 > threshold:
            continue

        co_2, idx_2, dist_2 = kd.find(mv2_co)
        if dist_2 is None or dist_2 > threshold:
            continue

        m_v1_actual = bm.verts[idx_1]
        m_v2_actual = bm.verts[idx_2]

        if m_v1_actual == m_v2_actual:
            continue

        m_edge = bm.edges.get((m_v1_actual, m_v2_actual))
        if not m_edge:
            continue

        if value_type == 'CREASE':
            m_edge[layer] = e[layer]
        elif value_type == 'SEAM':
            m_edge.seam = e.seam
        elif value_type == 'SHARP':
            m_edge.smooth = e.smooth

        matched_count += 1

    bmesh.update_edit_mesh(mesh)
    return matched_count


class OBJECT_OT_MirrorCrease(bpy.types.Operator):
    bl_idname = "object.mirror_crease"
    bl_label = "Mirror Crease"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.mode == 'EDIT_MESH' and context.edit_object is not None

    def execute(self, context):
        matched = mirror_edge_value(context, 'CREASE')
        if matched == 'CANCELLED':
            self.report({'ERROR'}, "No object in edit mode!")
            return {'CANCELLED'}
        self.report({'INFO'}, f"Mirrored crease on {matched} edge(s).")
        return {'FINISHED'}


class OBJECT_OT_MirrorSeam(bpy.types.Operator):
    bl_idname = "object.mirror_seam"
    bl_label = "Mirror Seam"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.mode == 'EDIT_MESH' and context.edit_object is not None

    def execute(self, context):
        matched = mirror_edge_value(context, 'SEAM')
        if matched == 'CANCELLED':
            self.report({'ERROR'}, "No object in edit mode!")
            return {'CANCELLED'}
        self.report({'INFO'}, f"Mirrored seam on {matched} edge(s).")
        return {'FINISHED'}


class OBJECT_OT_MirrorSharp(bpy.types.Operator):
    bl_idname = "object.mirror_sharp"
    bl_label = "Mirror Sharp"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return context.mode == 'EDIT_MESH' and context.edit_object is not None

    def execute(self, context):
        matched = mirror_edge_value(context, 'SHARP')
        if matched == 'CANCELLED':
            self.report({'ERROR'}, "No object in edit mode!")
            return {'CANCELLED'}
        self.report({'INFO'}, f"Mirrored sharp on {matched} edge(s).")
        return {'FINISHED'}


# ---------------------------------------------------------------------------
# VertR2 - Vertex Gradient
# ---------------------------------------------------------------------------

VERTEX_GRADIENT_START_COLOR = (0.0, 0.0, 0.0, 1.0)

VERTEX_GRADIENT_AXIS_MAP = {
    'X_POS': (0, True),
    'X_NEG': (0, False),
    'Y_POS': (1, True),
    'Y_NEG': (1, False),
    'Z_POS': (2, True),
    'Z_NEG': (2, False),
}


def _ensure_active_color_attribute(mesh):
    attrs = mesh.color_attributes
    if attrs.active_color is not None:
        return attrs.active_color
    if len(attrs) > 0:
        attrs.active_color_index = 0
        return attrs.active_color
    attr = attrs.new(name="Color", type='FLOAT_COLOR', domain='POINT')
    attrs.active_color_index = len(attrs) - 1
    return attr


def _get_vertex_local_coords(mesh, context):
    if context.mode == 'EDIT_MESH':
        bm = bmesh.from_edit_mesh(mesh)
        bm.verts.ensure_lookup_table()
        return [v.co.copy() for v in bm.verts]
    return [v.co.copy() for v in mesh.vertices]


def _set_attribute_color(color_data, color):
    color_data.color = color
    color_data.color_srgb = color


def _write_vertex_colors(mesh, color_attr, vertex_colors):
    if color_attr.domain == 'POINT':
        for i, color in enumerate(vertex_colors):
            _set_attribute_color(color_attr.data[i], color)
    elif color_attr.domain == 'CORNER':
        for loop in mesh.loops:
            _set_attribute_color(color_attr.data[loop.index], vertex_colors[loop.vertex_index])
    else:
        raise ValueError(f"Unsupported color attribute domain: {color_attr.domain}")


def _lerp_color(start, end, t):
    return tuple(start[i] + (end[i] - start[i]) * t for i in range(4))


class VertexGradientProperties(PropertyGroup):
    axis_direction: EnumProperty(
        name="Axis Direction",
        description="Axis and direction for the gradient",
        items=[
            ('X_POS', "+X", "Minimum X is black, maximum X is end color"),
            ('X_NEG', "-X", "Maximum X is black, minimum X is end color"),
            ('Y_POS', "+Y", "Minimum Y is black, maximum Y is end color"),
            ('Y_NEG', "-Y", "Maximum Y is black, minimum Y is end color"),
            ('Z_POS', "+Z", "Minimum Z is black, maximum Z is end color"),
            ('Z_NEG', "-Z", "Maximum Z is black, minimum Z is end color"),
        ],
        default='Z_POS',
    )
    end_color: FloatVectorProperty(
        name="End Color",
        description="Color applied at the gradient maximum (t=1)",
        subtype='COLOR',
        size=4,
        min=0.0,
        max=1.0,
        default=(0.0, 1.0, 0.0, 1.0),
    )


class MESH_OT_apply_vertex_gradient(Operator):
    bl_idname = "mesh.apply_vertex_gradient"
    bl_label = "Apply Vertex Gradient"
    bl_description = "Apply a linear vertex color gradient along the selected axis"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        obj = context.object
        return obj is not None and obj.type == 'MESH' and context.mode in {'OBJECT', 'EDIT_MESH'}

    def execute(self, context):
        obj = context.object
        mesh = obj.data
        props = context.scene.vertex_gradient_props

        color_attr = _ensure_active_color_attribute(mesh)
        if color_attr is None:
            self.report({'ERROR'}, "Could not create or access a color attribute")
            return {'CANCELLED'}

        axis_idx, positive_is_one = VERTEX_GRADIENT_AXIS_MAP[props.axis_direction]
        end_color = tuple(props.end_color)
        start_color = VERTEX_GRADIENT_START_COLOR

        vert_coords = _get_vertex_local_coords(mesh, context)
        if not vert_coords:
            self.report({'WARNING'}, "Mesh has no vertices")
            return {'CANCELLED'}

        axis_values = [co[axis_idx] for co in vert_coords]
        min_val = min(axis_values)
        max_val = max(axis_values)
        range_val = max_val - min_val

        if range_val == 0.0:
            vertex_colors = [start_color] * len(vert_coords)
            _write_vertex_colors(mesh, color_attr, vertex_colors)
            mesh.update()
            if context.mode == 'EDIT_MESH':
                bmesh.update_edit_mesh(mesh, loop_triangles=False, destructive=False)
            self.report({'INFO'}, "Flat mesh on selected axis; applied start color (black) to all vertices")
            return {'FINISHED'}

        vertex_colors = []
        for co in vert_coords:
            t = (co[axis_idx] - min_val) / range_val
            if not positive_is_one:
                t = 1.0 - t
            vertex_colors.append(_lerp_color(start_color, end_color, t))

        try:
            _write_vertex_colors(mesh, color_attr, vertex_colors)
        except ValueError as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}

        mesh.update()
        if context.mode == 'EDIT_MESH':
            bmesh.update_edit_mesh(mesh, loop_triangles=False, destructive=False)

        self.report({'INFO'}, f"Vertex gradient applied on {color_attr.name} ({len(vert_coords)} vertices)")
        return {'FINISHED'}


# ---------------------------------------------------------------------------
# WeightR2 - UIList, Properties, Operators, Helpers
# ---------------------------------------------------------------------------

class WEIGHTR2_UL_vertex_groups(UIList):
    """Lists the object's vertex groups the same way the Properties panel does."""

    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        if self.layout_type in {"DEFAULT", "COMPACT"}:
            layout.prop(item, "name", text="", emboss=False, icon="GROUP_VERTEX")
        elif self.layout_type in {"GRID"}:
            layout.alignment = "CENTER"
            layout.prop(item, "name", text="", emboss=False, icon="GROUP_VERTEX")


class WeightCollectionGroupItem(PropertyGroup):
    group_name: StringProperty(
        name="Vertex Group",
        description="Name of the vertex group in this collection",
        default="",
    )


class WeightCollectionItem(PropertyGroup):
    name: StringProperty(
        name="Name",
        description="Name of this weight collection",
        default="Collection",
    )

    groups: CollectionProperty(
        name="Groups",
        description="Vertex groups contained in this collection",
        type=WeightCollectionGroupItem,
    )

    active_group_index: IntProperty(
        name="Active Group Index",
        description="Active group index inside this collection",
        default=-1,
    )


class WeightCollectionsProperties(PropertyGroup):
    collections: CollectionProperty(
        name="Collections",
        description="Weight collections for this object",
        type=WeightCollectionItem,
    )

    active_collection_index: IntProperty(
        name="Active Collection",
        description="Active weight collection index",
        default=-1,
    )


class OBJECT_OT_weight_collection_add(Operator):
    bl_idname = "object.weight_collection_add"
    bl_label = "Add Weight Collection"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        obj = context.object
        return obj is not None and obj.type == 'MESH'

    def execute(self, context):
        obj = context.object
        props = obj.weight_collections_props

        new_item = props.collections.add()

        base_name = "Collection"
        existing_names = {c.name for c in props.collections}
        name = base_name
        index = 1
        while name in existing_names:
            index += 1
            name = f"{base_name}.{index:03d}"

        new_item.name = name

        props.active_collection_index = len(props.collections) - 1

        return {'FINISHED'}


class OBJECT_OT_weight_collection_remove(Operator):
    bl_idname = "object.weight_collection_remove"
    bl_label = "Remove Weight Collection"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        obj = context.object
        if obj is None or obj.type != 'MESH':
            return False
        props = getattr(obj, "weight_collections_props", None)
        return (
            props is not None
            and len(props.collections) > 0
            and 0 <= props.active_collection_index < len(props.collections)
        )

    def execute(self, context):
        obj = context.object
        props = obj.weight_collections_props

        idx = props.active_collection_index
        if 0 <= idx < len(props.collections):
            props.collections.remove(idx)
            if len(props.collections) == 0:
                props.active_collection_index = -1
            else:
                props.active_collection_index = min(idx, len(props.collections) - 1)

        return {'FINISHED'}


class OBJECT_OT_weight_collection_add_group(Operator):
    bl_idname = "object.weight_collection_add_group"
    bl_label = "Add Active Group to Collection"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        obj = context.object
        if obj is None or obj.type != 'MESH':
            return False
        if not obj.vertex_groups:
            return False
        props = getattr(obj, "weight_collections_props", None)
        if props is None or len(props.collections) == 0:
            return False
        return 0 <= props.active_collection_index < len(props.collections)

    def execute(self, context):
        obj = context.object
        props = obj.weight_collections_props

        vg_index = obj.vertex_groups.active_index
        if vg_index < 0 or vg_index >= len(obj.vertex_groups):
            self.report({'WARNING'}, "No active vertex group selected")
            return {'CANCELLED'}

        vg = obj.vertex_groups[vg_index]
        collection = props.collections[props.active_collection_index]

        for g in collection.groups:
            if g.group_name == vg.name:
                self.report({'INFO'}, f"Vertex group '{vg.name}' is already in this collection")
                return {'CANCELLED'}

        item = collection.groups.add()
        item.group_name = vg.name

        return {'FINISHED'}


class WEIGHTR2_OT_set_vertex_weight(Operator):
    bl_idname = "weightr2.set_vertex_weight"
    bl_label = "Set Vertex Weight"
    bl_options = {"REGISTER", "UNDO"}

    vertex_index: IntProperty(name="Vertex Index", default=-1)
    group_name: StringProperty(name="Group", default="")
    weight: FloatProperty(
        name="Weight",
        default=0.0,
        min=0.0,
        max=1.0,
        soft_min=0.0,
        soft_max=1.0,
        step=10,
        precision=3,
    )

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=280)

    def draw(self, context):
        layout = self.layout
        layout.prop(self, "weight", slider=True)

    def execute(self, context):
        obj = context.object
        if not obj or obj.type != "MESH" or self.group_name not in obj.vertex_groups:
            return {"CANCELLED"}
        if self.vertex_index < 0 or self.vertex_index >= len(obj.data.vertices):
            return {"CANCELLED"}
        w = max(0.0, min(1.0, self.weight))
        prev_mode = obj.mode
        try:
            if prev_mode != "OBJECT":
                bpy.ops.object.mode_set(mode="OBJECT")
            obj.vertex_groups[self.group_name].add([self.vertex_index], w, "REPLACE")
        finally:
            if prev_mode != "OBJECT" and obj.mode == "OBJECT":
                bpy.ops.object.mode_set(mode=prev_mode)
        return {"FINISHED"}


class WEIGHTR2_OT_set_active_vertex_group(Operator):
    bl_idname = "weightr2.set_active_vertex_group"
    bl_label = "Set Active Vertex Group"
    bl_options = {"REGISTER", "UNDO"}

    group_name: StringProperty(
        name="Group Name",
        description="Name of the vertex group to make active",
        default="",
    )

    @classmethod
    def poll(cls, context):
        obj = context.object
        return obj is not None and obj.type == "MESH" and obj.vertex_groups

    def execute(self, context):
        obj = context.object
        if self.group_name not in obj.vertex_groups:
            self.report({"WARNING"}, f"Vertex group '{self.group_name}' not found")
            return {"CANCELLED"}
        idx = obj.vertex_groups.find(self.group_name)
        obj.vertex_groups.active_index = idx
        return {"FINISHED"}


class OBJECT_OT_weight_collection_remove_group(Operator):
    bl_idname = "object.weight_collection_remove_group"
    bl_label = "Remove Group from Collection"
    bl_options = {'REGISTER', 'UNDO'}

    group_name: StringProperty(
        name="Group Name",
        description="Vertex group name to remove from collection",
        default="",
    )

    @classmethod
    def poll(cls, context):
        obj = context.object
        if obj is None or obj.type != 'MESH':
            return False
        props = getattr(obj, "weight_collections_props", None)
        if props is None or len(props.collections) == 0:
            return False
        return 0 <= props.active_collection_index < len(props.collections)

    def execute(self, context):
        obj = context.object
        props = obj.weight_collections_props
        collection = props.collections[props.active_collection_index]

        remove_index = -1
        for idx, g in enumerate(collection.groups):
            if g.group_name == self.group_name:
                remove_index = idx
                break

        if remove_index == -1:
            self.report({'WARNING'}, f"Group '{self.group_name}' not found in collection")
            return {'CANCELLED'}

        collection.groups.remove(remove_index)
        if collection.active_group_index >= len(collection.groups):
            collection.active_group_index = len(collection.groups) - 1

        return {'FINISHED'}


def _get_vertex_weight_pairs(obj, mesh, v_index):
    if v_index < 0 or v_index >= len(mesh.vertices):
        return []
    vertex = mesh.vertices[v_index]
    pairs = [(g.group, g.weight) for g in vertex.groups if 0 <= g.group < len(obj.vertex_groups)]
    if not pairs:
        try:
            dg = bpy.context.evaluated_depsgraph_get()
            obj_eval = obj.evaluated_get(dg)
            meval = obj_eval.data
            if v_index < len(meval.vertices):
                vertex = meval.vertices[v_index]
                pairs = [(g.group, g.weight) for g in vertex.groups if 0 <= g.group < len(obj.vertex_groups)]
        except Exception:
            pass
    return pairs


def _get_selected_vertex_indices(context):
    obj = context.object
    if obj is None or obj.type != "MESH":
        return []
    mesh = obj.data
    if context.mode == "EDIT_MESH":
        try:
            bm = bmesh.from_edit_mesh(mesh)
            if bm is None:
                return [v.index for v in mesh.vertices if v.select]
            return [v.index for v in bm.verts if v.select]
        except Exception:
            return [v.index for v in mesh.vertices if v.select]
    return [v.index for v in mesh.vertices if v.select]


def _draw_weightr2_panel(layout, context):
    obj = context.object
    if obj is None or obj.type != "MESH":
        layout.label(text="Select a mesh object", icon="ERROR")
        return

    box = layout.box()
    box.label(text="Vertex Groups", icon="GROUP_VERTEX")
    if obj.vertex_groups:
        row = box.row()
        row.template_list(
            "WEIGHTR2_UL_vertex_groups",
            "",
            obj,
            "vertex_groups",
            obj.vertex_groups,
            "active_index",
            rows=5,
        )
    else:
        box.label(text="No vertex groups on object", icon="INFO")

    props = obj.weight_collections_props
    col_box = layout.box()
    header = col_box.row()
    header.label(text="Weight Collections", icon="OUTLINER_COLLECTION")
    header.operator("object.weight_collection_add", text="", icon="ADD")
    header.operator("object.weight_collection_remove", text="", icon="REMOVE")
    row = col_box.row()
    row.template_list(
        "UI_UL_list",
        "WEIGHTR2_Collections",
        props,
        "collections",
        props,
        "active_collection_index",
        rows=3,
    )
    active_collection = None
    if 0 <= props.active_collection_index < len(props.collections):
        active_collection = props.collections[props.active_collection_index]
    if active_collection:
        groups_box = col_box.box()
        groups_box.label(text="Groups in Collection", icon="GROUP_VERTEX")
        if active_collection.groups:
            for g in active_collection.groups:
                row = groups_box.row(align=True)
                idx = obj.vertex_groups.find(g.group_name) if g.group_name in obj.vertex_groups else -1
                is_active = idx >= 0 and obj.vertex_groups.active_index == idx
                op = row.operator(
                    "weightr2.set_active_vertex_group",
                    text=g.group_name,
                    icon="RADIOBUT_ON" if is_active else "RADIOBUT_OFF",
                )
                op.group_name = g.group_name
                op = row.operator("object.weight_collection_remove_group", text="", icon="X")
                op.group_name = g.group_name
        else:
            groups_box.label(text="No groups in this collection", icon="INFO")
        controls = col_box.row(align=True)
        controls.operator("object.weight_collection_add_group", text="Add Active Group", icon="ADD")

    weights_box = layout.box()
    weights_box.label(text="Selected Vertex Weights", icon="VERTEXSEL")
    mesh = obj.data
    selected_vertex_indices = _get_selected_vertex_indices(context)
    if not selected_vertex_indices:
        weights_box.label(text="No selected vertices.", icon="INFO")
        if context.mode == "EDIT_MESH":
            weights_box.label(text="Select vertices in Edit mode.")
        elif context.mode == "WEIGHT_PAINT":
            weights_box.label(text="Use Vertex Selection mask or select in Edit mode first.")
        else:
            weights_box.label(text="Switch to Edit or Weight Paint and select vertices.")
        return
    v_index = selected_vertex_indices[0]
    weight_pairs = _get_vertex_weight_pairs(obj, mesh, v_index)
    if not weight_pairs:
        weights_box.label(text=f"Vertex {v_index} has no weights", icon="INFO")
        return

    for group_index, weight in weight_pairs:
        if group_index < 0 or group_index >= len(obj.vertex_groups):
            continue
        vg_name = obj.vertex_groups[group_index].name
        is_active = obj.vertex_groups.active_index == group_index
        row = weights_box.row(align=True)
        op = row.operator(
            "weightr2.set_active_vertex_group",
            text=vg_name,
            icon="RADIOBUT_ON" if is_active else "RADIOBUT_OFF",
        )
        op.group_name = vg_name
        op_weight = row.operator("weightr2.set_vertex_weight", text=f"{weight:.3f}")
        op_weight.vertex_index = v_index
        op_weight.group_name = vg_name
        op_weight.weight = weight


# ---------------------------------------------------------------------------
# R2Tools Panels - one collapsible section per tool
# ---------------------------------------------------------------------------

class R2TOOLS_PT_ShapeKeys(bpy.types.Panel):
    bl_label = "Shape Keys"
    bl_idname = "R2TOOLS_PT_ShapeKeys"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'R2Tools'
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        layout = self.layout
        obj = context.object

        if obj and obj.type == 'MESH' and obj.data.shape_keys:
            row = layout.row()
            row.template_list(
                "MESH_UL_shape_keys",
                "",
                obj.data.shape_keys,
                "key_blocks",
                obj,
                "active_shape_key_index",
                rows=5,
            )

            row = layout.row()
            row.operator("shaper2.create_symmetry", text="Create Symmetry")
        else:
            layout.label(text="Please select a mesh with shape keys.")


class R2TOOLS_PT_ShapeKeyTransfer(bpy.types.Panel):
    bl_label = "Shape Key Transfer"
    bl_idname = "R2TOOLS_PT_ShapeKeyTransfer"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'R2Tools'
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False

        obj = context.active_object
        if not obj or obj.type != 'MESH':
            layout.label(text="Active object must be a mesh", icon='ERROR')
            return

        props = obj.shape_key_transfer_props

        layout.prop(props, "enabled")

        if not props.enabled:
            return

        layout.prop(props, "source_object")

        source_obj = props.source_object
        if not source_obj or source_obj.type != 'MESH' or not source_obj.data.shape_keys:
            layout.label(text="Source object has no shape keys", icon='ERROR')
            return

        layout.prop(props, "transfer_mode")

        vertex_count_mismatch = len(obj.data.vertices) != len(source_obj.data.vertices)
        if props.transfer_mode == 'FULL' and vertex_count_mismatch:
            layout.label(text="Objects have different vertex counts", icon='ERROR')
            layout.label(text=f"Source: {len(source_obj.data.vertices)}, Target: {len(obj.data.vertices)}")
            layout.label(text="Switch to 'Names Only' mode or use objects with same vertex count")
            return
        elif props.transfer_mode == 'NAMES_ONLY' and vertex_count_mismatch:
            box = layout.box()
            box.label(text="Different vertex counts detected", icon='INFO')
            box.label(text=f"Source: {len(source_obj.data.vertices)}, Target: {len(obj.data.vertices)}")
            box.label(text="Only shape key names and values will be transferred")

        if source_obj:
            layout.prop(props, "only_selected_vertices")

        row = layout.row()
        row.scale_y = 1.5
        transfer_text = "Transfer All (Full Data)" if props.transfer_mode == 'FULL' else "Transfer All (Names Only)"
        row.operator("object.transfer_all_shape_keys", text=transfer_text, icon='IMPORT')

        row = layout.row()
        row.scale_y = 1.5
        row.operator("object.transfer_drivers", text="Transfer Drivers", icon='DRIVER')

        box = layout.box()
        box.label(text="Available Shape Keys:")

        for key in source_obj.data.shape_keys.key_blocks:
            if key.name == "Basis":
                continue

            row = box.row(align=True)
            row.label(text=key.name)

            if obj.data.shape_keys and key.name in obj.data.shape_keys.key_blocks:
                icon = 'CHECKMARK'
            else:
                icon = 'NONE'

            transfer_button_text = "Transfer" if props.transfer_mode == 'FULL' else "Transfer Name"
            op = row.operator("object.transfer_shape_key", text=transfer_button_text, icon=icon)
            op.shape_key_name = key.name


class R2TOOLS_PT_VertexTransfer(bpy.types.Panel):
    bl_label = "Vertex Transfer"
    bl_idname = "R2TOOLS_PT_VertexTransfer"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'R2Tools'
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        layout = self.layout
        scene = context.scene

        try:
            vertex_transfer_props = scene.vertex_transfer_props
        except Exception:
            layout.label(text="Error: Properties not found")
            return

        layout.label(text="Select Objects:")
        col = layout.column()
        col.prop(vertex_transfer_props, "source_object", text="Source")
        col.prop(vertex_transfer_props, "target_object", text="Target")

        box = layout.box()
        box.label(text="Transfer Settings:")

        row = box.row()
        row.prop(vertex_transfer_props, "blend_factor", slider=True)

        row = box.row()
        row.prop(vertex_transfer_props, "transfer_to_active_shapekey")

        row = box.row()
        row.prop(vertex_transfer_props, "only_selected_vertices")

        box.operator("mesh.transfer_vertex_positions", text="Transfer Vertex Positions")

        layout.operator("mesh.check_vertex_counts", icon='CHECKMARK')

        if vertex_transfer_props.target_object:
            sk_create_box = layout.box()
            sk_create_box.label(text="ShapeKey Management:")
            sk_create_box.operator("mesh.create_transfer_shapekey", icon='ADD')

        if vertex_transfer_props.source_object and vertex_transfer_props.source_object.data.shape_keys:
            sk_box = layout.box()
            sk_box.label(text="Source ShapeKeys:", icon='SHAPEKEY_DATA')
            for kb in vertex_transfer_props.source_object.data.shape_keys.key_blocks:
                if kb.value > 0:
                    sk_box.label(text=f"{kb.name}: {kb.value:.2f}", icon='KEYTYPE_KEYFRAME_VEC')

        if vertex_transfer_props.target_object and vertex_transfer_props.target_object.data.shape_keys:
            sk_box = layout.box()
            sk_box.label(text="Target ShapeKeys:", icon='SHAPEKEY_DATA')
            active_key_index = vertex_transfer_props.target_object.active_shape_key_index
            if active_key_index >= 0:
                active_key = vertex_transfer_props.target_object.data.shape_keys.key_blocks[active_key_index]
                sk_box.label(text=f"Active: {active_key.name}", icon='RADIOBUT_ON')
            else:
                sk_box.label(text="No active shapekey", icon='RADIOBUT_OFF')

        box = layout.box()
        box.label(text="Information", icon='INFO')
        box.label(text="Transfers vertex positions based")
        box.label(text="on vertex indices.")
        box.label(text="Includes active shapekeys in calculation")


class R2TOOLS_PT_VertAxis(bpy.types.Panel):
    bl_label = "Axis Selection"
    bl_idname = "R2TOOLS_PT_VertAxis"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'R2Tools'
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        props = scene.axis_select_props

        box = layout.box()
        row = box.row()
        row.label(text="X Axis")
        row.prop(props, "x_pos", toggle=True, text="+")
        row.prop(props, "x_neg", toggle=True, text="-")

        box = layout.box()
        row = box.row()
        row.label(text="Y Axis")
        row.prop(props, "y_pos", toggle=True, text="+")
        row.prop(props, "y_neg", toggle=True, text="-")

        box = layout.box()
        row = box.row()
        row.label(text="Z Axis")
        row.prop(props, "z_pos", toggle=True, text="+")
        row.prop(props, "z_neg", toggle=True, text="-")

        layout.operator("object.select_axis_vertices", text="Select Vertices")
        layout.operator("object.deselect_axis_vertices", text="Deselect Vertices")


class R2TOOLS_PT_VertCenter(bpy.types.Panel):
    bl_label = "Center Selection"
    bl_idname = "R2TOOLS_PT_VertCenter"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'R2Tools'
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        props = scene.axis_select_props

        row = layout.row()
        row.label(text="Axes:")
        row.prop(props, "use_x", toggle=True)
        row.prop(props, "use_y", toggle=True)
        row.prop(props, "use_z", toggle=True)

        layout.prop(props, "center_threshold")
        layout.operator("object.select_center_vertices", text="Select Center Vertices")


class R2TOOLS_PT_VertSymmetry(bpy.types.Panel):
    bl_label = "Symmetry Snap"
    bl_idname = "R2TOOLS_PT_VertSymmetry"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'R2Tools'
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        props = scene.axis_select_props

        layout.prop(props, "sym_axis", text="Mirror Axis")
        layout.prop(props, "sym_threshold")
        layout.operator("object.snap_to_symmetry", text="Snap to Symmetry")
        layout.operator("object.snap_to_middle", text="Snap to Middle")

        layout.separator(factor=0.5)
        layout.operator("object.check_symmetry", text="Check Symmetry", icon='VIEWZOOM')


class R2TOOLS_PT_VertMirror(bpy.types.Panel):
    bl_label = "Mirror Tools"
    bl_idname = "R2TOOLS_PT_VertMirror"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'R2Tools'
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        layout = self.layout
        scene = context.scene
        props = scene.axis_select_props

        layout.label(text="Applies to selection:")
        layout.prop(props, "mirror_direction", text="")

        row = layout.row(align=True)
        row.operator("object.mirror_crease", text="Crease")
        row.operator("object.mirror_seam", text="Seam")
        row.operator("object.mirror_sharp", text="Sharp")


class R2TOOLS_PT_VertexGradient(bpy.types.Panel):
    bl_label = "Vertex Gradient"
    bl_idname = "R2TOOLS_PT_VertexGradient"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'R2Tools'
    bl_options = {'DEFAULT_CLOSED'}

    @classmethod
    def poll(cls, context):
        obj = context.object
        return obj is not None and obj.type == 'MESH'

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False
        props = context.scene.vertex_gradient_props

        layout.prop(props, "axis_direction")
        layout.prop(props, "end_color", text="Color (1)")
        layout.operator("mesh.apply_vertex_gradient", text="Apply Vertex Gradient")


class R2TOOLS_PT_WeightCollections(bpy.types.Panel):
    """Weight Collections - visible in every mode."""
    bl_label = "Weight Collections"
    bl_idname = "R2TOOLS_PT_WeightCollections"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'R2Tools'
    bl_options = {'DEFAULT_CLOSED'}

    @classmethod
    def poll(cls, context):
        obj = context.object
        return obj is not None and obj.type == "MESH"

    def draw(self, context):
        _draw_weightr2_panel(self.layout, context)


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------

classes = (
    # ShapeR2
    ShapeKeyTransferProperties,
    ShapeKeyItem,
    OBJECT_OT_TransferShapeKey,
    OBJECT_OT_TransferAllShapeKeys,
    OBJECT_OT_TransferDrivers,
    SHAPER2_OT_CreateSymmetry,
    VertexTransferProperties,
    MESH_OT_transfer_vertex_positions,
    MESH_OT_check_vertex_counts,
    MESH_OT_create_transfer_shapekey,
    # VertR2
    AxisSelectProperties,
    OBJECT_OT_SelectAxisVertices,
    OBJECT_OT_DeselectAxisVertices,
    OBJECT_OT_SelectCenterVertices,
    OBJECT_OT_SnapToSymmetry,
    OBJECT_OT_SnapToMiddle,
    OBJECT_OT_CheckSymmetry,
    OBJECT_OT_MirrorCrease,
    OBJECT_OT_MirrorSeam,
    OBJECT_OT_MirrorSharp,
    VertexGradientProperties,
    MESH_OT_apply_vertex_gradient,
    # WeightR2
    WEIGHTR2_UL_vertex_groups,
    WeightCollectionGroupItem,
    WeightCollectionItem,
    WeightCollectionsProperties,
    OBJECT_OT_weight_collection_add,
    OBJECT_OT_weight_collection_remove,
    OBJECT_OT_weight_collection_add_group,
    OBJECT_OT_weight_collection_remove_group,
    WEIGHTR2_OT_set_vertex_weight,
    WEIGHTR2_OT_set_active_vertex_group,
    # R2Tools Panels (one collapsible section each)
    R2TOOLS_PT_ShapeKeys,
    R2TOOLS_PT_ShapeKeyTransfer,
    R2TOOLS_PT_VertexTransfer,
    R2TOOLS_PT_VertAxis,
    R2TOOLS_PT_VertCenter,
    R2TOOLS_PT_VertSymmetry,
    R2TOOLS_PT_VertMirror,
    R2TOOLS_PT_VertexGradient,
    R2TOOLS_PT_WeightCollections,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)

    bpy.types.Scene.axis_select_props = bpy.props.PointerProperty(type=AxisSelectProperties)
    bpy.types.Scene.vertex_gradient_props = PointerProperty(type=VertexGradientProperties)
    bpy.types.Scene.vertex_transfer_props = PointerProperty(type=VertexTransferProperties)
    bpy.types.Object.shape_key_transfer_props = PointerProperty(type=ShapeKeyTransferProperties)
    bpy.types.Object.weight_collections_props = PointerProperty(type=WeightCollectionsProperties)


def unregister():
    if hasattr(bpy.types.Scene, "axis_select_props"):
        del bpy.types.Scene.axis_select_props
    if hasattr(bpy.types.Scene, "vertex_gradient_props"):
        del bpy.types.Scene.vertex_gradient_props
    if hasattr(bpy.types.Scene, "vertex_transfer_props"):
        del bpy.types.Scene.vertex_transfer_props
    if hasattr(bpy.types.Object, "shape_key_transfer_props"):
        del bpy.types.Object.shape_key_transfer_props
    if hasattr(bpy.types.Object, "weight_collections_props"):
        del bpy.types.Object.weight_collections_props

    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)


if __name__ == "__main__":
    register()
