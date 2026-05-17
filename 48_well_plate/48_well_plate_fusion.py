"""Fusion 360 script for a 48-well vial holder plate.

How to run in Autodesk Fusion 360:
1. Open Fusion 360.
2. Go to Utilities > Add-ins > Scripts and Add-ins.
3. Select the Scripts tab.
4. Click the green plus/add button and choose the folder containing this file.
5. Select this script and click Run.

This script follows the same modelling approach as 8_well_plate_fusion.py:
- rectangular printable plate body
- blind circular wells cut from the top face
- shallow top counterbores
- conservative outside edge softening
- engraved side labels using native Fusion SketchText cuts

The 48-well layout is derived from:
greenaway_48_wellplate_3750ul.json
"""

import traceback

import adsk.core
import adsk.fusion


# ---------------------------------------------------------------------------
# Parameters
# ---------------------------------------------------------------------------

version = "v1.0"

# The JSON labware footprint is 127.38 x 85.28 mm. The existing 8-well Fusion
# plate uses a printable 125 x 85 mm body, so this model keeps that same
# printable footprint while centring the JSON-derived well grid.
plate_length = 125.0
plate_width = 85.0
plate_height = 15.0

outer_edge_fillet = 2.0
outer_edge_chamfer = 0.5

# JSON-derived layout and nominal well geometry.
json_x_dimension = 127.38
json_y_dimension = 85.28
json_well_diameter = 10.59
json_well_depth = 46.49
json_well_z = 3.51

# The 48-well JSON has 8 columns x 6 rows on a 13 mm pitch.
x_spacing = 13.0
y_spacing = 13.0

# Treat the JSON well diameter as the nominal insert/opening diameter and add
# printable clearance. 11.6 mm gives 1.01 mm total clearance while keeping
# 1.4 mm main wall thickness between wells at 13.0 mm pitch.
target_insert_diameter = json_well_diameter
hole_diameter = 11.6
hole_depth = 13.0

# Counterbore is deliberately small because the 48-well spacing is tight.
top_rim_diameter = 12.2
top_rim_depth = 0.7
well_entry_chamfer = 0.15

x_positions = [
    -3.5 * x_spacing,
    -2.5 * x_spacing,
    -1.5 * x_spacing,
    -0.5 * x_spacing,
    0.5 * x_spacing,
    1.5 * x_spacing,
    2.5 * x_spacing,
    3.5 * x_spacing,
]

# Stored lower-to-upper for geometry generation. Row-label mapping below uses
# A as the upper row and F as the lower row, matching the Opentrons JSON.
y_positions = [
    -2.5 * y_spacing,
    -1.5 * y_spacing,
    -0.5 * y_spacing,
    0.5 * y_spacing,
    1.5 * y_spacing,
    2.5 * y_spacing,
]

hole_positions = [(x, y) for y in y_positions for x in x_positions]

# Side label parameters. The front side follows the existing 8-well convention:
# this side faces the back of the machine, so the visible order is reversed.
add_front_column_labels = True
add_row_labels = True
add_plate_id_label = True

column_labels = ["1", "2", "3", "4", "5", "6", "7", "8"]
front_side_display_labels = ["8", "7", "6", "5", "4", "3", "2", "1"]
row_labels = ["F", "E", "D", "C", "B", "A"]
plate_id_text = "Angze"
opposite_short_side_text = "ETS-01"

side_label_font = "Arial"
side_label_size = 6.0
side_label_depth = 0.8
side_label_z = 0.0

front_text_rotation_deg = 180
right_side_text_rotation_deg = 180
back_side_text_rotation_deg = 180
opposite_short_side_text_rotation_deg = 180

front_text_x_offset = 0.0
right_text_y_offset = 0.0
back_text_x_offset = 0.0
opposite_short_text_y_offset = 0.0

# Fusion body is extruded from Z=0 to Z=plate_height, so this offset places
# side_label_z=0.0 at the visual centre of the side wall.
front_text_z_offset = plate_height / 2.0
right_text_z_offset = front_text_z_offset
back_text_z_offset = front_text_z_offset
opposite_short_text_z_offset = front_text_z_offset

front_text_cut_direction = -1
right_text_cut_direction = -1
back_text_cut_direction = -1
opposite_short_text_cut_direction = -1

strict_text = True
hide_label_sketches_after_cut = True

front_text_flip_horizontal = (front_text_rotation_deg % 360) == 0
front_text_flip_vertical = (front_text_rotation_deg % 360) == 0
right_text_flip_horizontal = (right_side_text_rotation_deg % 360) == 0
right_text_flip_vertical = (right_side_text_rotation_deg % 360) == 0
back_text_flip_horizontal = (back_side_text_rotation_deg % 360) == 0
back_text_flip_vertical = (back_side_text_rotation_deg % 360) == 0
opposite_short_text_flip_horizontal = (
    opposite_short_side_text_rotation_deg % 360
) == 0
opposite_short_text_flip_vertical = (
    opposite_short_side_text_rotation_deg % 360
) == 0

stl_filename = "vial_plate_48_well_v1.stl"
step_filename = "vial_plate_48_well_v1.step"

component_name = "VIAL_PLATE_48_WELL_V1"
body_name = "vial_plate_48_well_v1_body"


# ---------------------------------------------------------------------------
# Unit helpers
# ---------------------------------------------------------------------------

def mm(value):
    """Convert millimetres to Fusion internal centimetres for raw coordinates."""
    return float(value) / 10.0


def value_mm(value):
    """Create a Fusion ValueInput from a millimetre value."""
    return adsk.core.ValueInput.createByString(f"{value} mm")


def make_point(x_mm, y_mm, z_mm=0.0):
    """Create a Point3D using millimetres."""
    return adsk.core.Point3D.create(mm(x_mm), mm(y_mm), mm(z_mm))


def close_cm(a, b, tolerance_mm=0.08):
    """Compare Fusion internal centimetre coordinates using a mm tolerance."""
    return abs(a - b) <= mm(tolerance_mm)


# ---------------------------------------------------------------------------
# Derived dimensions and label mapping
# ---------------------------------------------------------------------------

def total_insert_clearance():
    """Return total diameter clearance relative to the JSON well diameter."""
    return hole_diameter - target_insert_diameter


def radial_insert_clearance():
    """Return radial clearance relative to the JSON well diameter."""
    return total_insert_clearance() / 2.0


def bottom_thickness():
    """Return the remaining material below the blind wells."""
    return plate_height - hole_depth


def main_wall_thickness():
    """Return minimum wall thickness between main wells."""
    return min(x_spacing, y_spacing) - hole_diameter


def visual_rim_to_rim_thickness():
    """Return minimum wall thickness between shallow top rims."""
    return min(x_spacing, y_spacing) - top_rim_diameter


def minimum_top_rim_edge_margin():
    """Return closest top-rim-to-outer-edge margin in XY."""
    half_length = plate_length / 2.0
    half_width = plate_width / 2.0
    rim_radius = top_rim_diameter / 2.0

    margins = []
    for x, y in hole_positions:
        margins.append(half_length - (abs(x) + rim_radius))
        margins.append(half_width - (abs(y) + rim_radius))

    return min(margins)


def row_y_map():
    """Return Opentrons row labels mapped upper-to-lower on the centred grid."""
    upper_to_lower = list(reversed(y_positions))
    return dict(zip(row_labels, upper_to_lower))


def front_label_positions():
    """Return front column labels in visible left-to-right display order."""
    return list(
        zip(
            front_side_display_labels,
            [x + front_text_x_offset for x in sorted(x_positions)],
        )
    )


def row_label_positions():
    """Return row labels and Y positions on the right short side."""
    mapping = row_y_map()
    return [(label, mapping[label] + right_text_y_offset) for label in row_labels]


def plate_id_position():
    """Return centred X position for the back-side plate ID."""
    return back_text_x_offset


def opposite_short_side_position():
    """Return centred Y position for optional left-side text."""
    return opposite_short_text_y_offset


def front_label_effective_z():
    return side_label_z + front_text_z_offset


def right_label_effective_z():
    return side_label_z + right_text_z_offset


def back_label_effective_z():
    return side_label_z + back_text_z_offset


def opposite_short_label_effective_z():
    return side_label_z + opposite_short_text_z_offset


def approximate_text_size(text, size):
    """Approximate text dimensions for validation and Fusion text boxes."""
    width = max(size * 0.65 * len(text), size * 0.55)
    height = size * 0.75
    return width, height


# ---------------------------------------------------------------------------
# Validation and warnings
# ---------------------------------------------------------------------------

def validate_parameters():
    """Raise errors for invalid or impossible geometry."""
    if plate_length <= 0 or plate_width <= 0 or plate_height <= 0:
        raise ValueError("Plate dimensions must be positive.")

    if hole_diameter <= 0 or hole_depth <= 0:
        raise ValueError("hole_diameter and hole_depth must be positive.")

    if hole_depth >= plate_height:
        raise ValueError("hole_depth must be less than plate_height.")

    if top_rim_diameter <= hole_diameter:
        raise ValueError("top_rim_diameter must be larger than hole_diameter.")

    if top_rim_depth <= 0 or top_rim_depth >= hole_depth:
        raise ValueError("top_rim_depth must be positive and less than hole_depth.")

    if top_rim_diameter >= min(x_spacing, y_spacing):
        raise ValueError(
            "top_rim_diameter is too large for the 13.0 mm 48-well pitch."
        )

    if outer_edge_fillet < 0 or outer_edge_chamfer < 0 or well_entry_chamfer < 0:
        raise ValueError("Edge treatment dimensions cannot be negative.")

    if outer_edge_fillet >= minimum_top_rim_edge_margin():
        raise ValueError("outer_edge_fillet is too large for the nearest rim margin.")

    half_length = plate_length / 2.0
    half_width = plate_width / 2.0
    top_rim_radius = top_rim_diameter / 2.0
    for x, y in hole_positions:
        if abs(x) + top_rim_radius >= half_length:
            raise ValueError(f"Top rim at x={x:.2f} mm exceeds the plate length.")
        if abs(y) + top_rim_radius >= half_width:
            raise ValueError(f"Top rim at y={y:.2f} mm exceeds the plate width.")

    if len(column_labels) != 8 or len(front_side_display_labels) != 8:
        raise ValueError("48-well plate must define exactly eight column labels.")

    if len(row_labels) != 6:
        raise ValueError("48-well plate must define exactly six row labels.")

    validate_label_position_text()


def validate_label_position_text():
    """Catch obvious side-label placement mistakes."""
    half_length = plate_length / 2.0
    half_width = plate_width / 2.0

    for text, x in front_label_positions():
        text_width, text_height = approximate_text_size(text, side_label_size)
        x_margin = half_length - (abs(x) + text_width / 2.0)
        z = front_label_effective_z()
        z_margin = min(z, plate_height - z) - text_height / 2.0
        if x_margin < 2.0 or z_margin < 2.0:
            raise ValueError(f"Front label '{text}' is too close to an edge.")

    for text, y in row_label_positions():
        text_width, text_height = approximate_text_size(text, side_label_size)
        y_margin = half_width - (abs(y) + text_width / 2.0)
        z = right_label_effective_z()
        z_margin = min(z, plate_height - z) - text_height / 2.0
        if y_margin < 2.0 or z_margin < 2.0:
            raise ValueError(f"Row label '{text}' is too close to an edge.")

    if add_plate_id_label and plate_id_text:
        text_width, text_height = approximate_text_size(plate_id_text, side_label_size)
        x_margin = half_length - (abs(plate_id_position()) + text_width / 2.0)
        z = back_label_effective_z()
        z_margin = min(z, plate_height - z) - text_height / 2.0
        if x_margin < 2.0 or z_margin < 2.0:
            raise ValueError("Plate ID text is too close to an edge.")

    if opposite_short_side_text:
        text_width, text_height = approximate_text_size(
            opposite_short_side_text, side_label_size
        )
        y_margin = half_width - (abs(opposite_short_side_position()) + text_width / 2.0)
        z = opposite_short_label_effective_z()
        z_margin = min(z, plate_height - z) - text_height / 2.0
        if y_margin < 2.0 or z_margin < 2.0:
            raise ValueError("Optional short-side text is too close to an edge.")


def print_relevant_warnings():
    """Return non-fatal printability warnings."""
    warnings_out = []

    if bottom_thickness() < 2.0:
        warnings_out.append(
            f"Bottom thickness is {bottom_thickness():.2f} mm; 2.0 mm is safer."
        )

    if total_insert_clearance() < 0.8:
        warnings_out.append(
            f"Total insert clearance is {total_insert_clearance():.2f} mm; "
            "dense FDM plates may need more."
        )

    if main_wall_thickness() < 1.0:
        warnings_out.append(
            f"Main well-to-well wall is {main_wall_thickness():.2f} mm."
        )

    if visual_rim_to_rim_thickness() < 0.5:
        warnings_out.append(
            f"Top rim-to-rim wall is {visual_rim_to_rim_thickness():.2f} mm."
        )

    return warnings_out


# ---------------------------------------------------------------------------
# Fusion geometry helpers
# ---------------------------------------------------------------------------

def create_component(root_component, name):
    """Create a new first-level component at the root origin."""
    transform = adsk.core.Matrix3D.create()
    occurrence = root_component.occurrences.addNewComponent(transform)
    component = occurrence.component
    component.name = name
    return component


def draw_centered_rectangle(sketch, length_mm, width_mm):
    """Draw a closed rectangle centred on the sketch origin."""
    half_length = length_mm / 2.0
    half_width = width_mm / 2.0

    p1 = make_point(-half_length, -half_width)
    p2 = make_point(half_length, -half_width)
    p3 = make_point(half_length, half_width)
    p4 = make_point(-half_length, half_width)

    lines = sketch.sketchCurves.sketchLines
    lines.addByTwoPoints(p1, p2)
    lines.addByTwoPoints(p2, p3)
    lines.addByTwoPoints(p3, p4)
    lines.addByTwoPoints(p4, p1)


def first_profile(sketch):
    """Return the first closed profile in a sketch."""
    if sketch.profiles.count < 1:
        raise RuntimeError(f"No closed profile found in sketch '{sketch.name}'.")
    return sketch.profiles.item(0)


def create_offset_plane(component, base_plane, offset_mm, name):
    """Create a construction plane by offsetting an existing Fusion plane."""
    planes = component.constructionPlanes
    plane_input = planes.createInput()
    plane_input.setByOffset(base_plane, value_mm(offset_mm))
    plane = planes.add(plane_input)
    plane.name = name
    return plane


def create_xy_offset_plane(component, z_mm, name):
    """Create a sketch plane parallel to XY at z_mm."""
    return create_offset_plane(component, component.xYConstructionPlane, z_mm, name)


def edge_spans_z(edge, z_min_mm, z_max_mm, tolerance_mm=0.08):
    """Return True when an edge spans roughly from z_min_mm to z_max_mm."""
    box = edge.boundingBox
    return (
        close_cm(box.minPoint.z, mm(z_min_mm), tolerance_mm)
        and close_cm(box.maxPoint.z, mm(z_max_mm), tolerance_mm)
    )


def edge_on_outer_corner(edge, tolerance_mm=0.15):
    """Return True for original external vertical corner edges."""
    box = edge.boundingBox
    half_length = plate_length / 2.0
    half_width = plate_width / 2.0

    at_x_corner = (
        close_cm(box.minPoint.x, mm(-half_length), tolerance_mm)
        or close_cm(box.maxPoint.x, mm(half_length), tolerance_mm)
    )
    at_y_corner = (
        close_cm(box.minPoint.y, mm(-half_width), tolerance_mm)
        or close_cm(box.maxPoint.y, mm(half_width), tolerance_mm)
    )

    return at_x_corner and at_y_corner and edge_spans_z(edge, 0.0, plate_height)


def edge_on_external_perimeter_plane(edge, z_mm, tolerance_mm=0.15):
    """Return True for external top or bottom perimeter edges."""
    box = edge.boundingBox
    half_length = plate_length / 2.0
    half_width = plate_width / 2.0

    on_requested_plane = (
        close_cm(box.minPoint.z, mm(z_mm), tolerance_mm)
        and close_cm(box.maxPoint.z, mm(z_mm), tolerance_mm)
    )
    if not on_requested_plane:
        return False

    spans_x_edge = (
        close_cm(box.minPoint.x, mm(-half_length), tolerance_mm)
        or close_cm(box.maxPoint.x, mm(half_length), tolerance_mm)
    )
    spans_y_edge = (
        close_cm(box.minPoint.y, mm(-half_width), tolerance_mm)
        or close_cm(box.maxPoint.y, mm(half_width), tolerance_mm)
    )
    return spans_x_edge or spans_y_edge


def collect_edges(body, predicate):
    """Collect body edges matching a predicate into a Fusion ObjectCollection."""
    edges = adsk.core.ObjectCollection.create()
    for edge in body.edges:
        if predicate(edge):
            edges.add(edge)
    return edges


def add_constant_fillet(component, edge_collection, radius_mm, warning_log, label):
    """Apply a fillet and warn instead of failing if Fusion rejects it."""
    if radius_mm <= 0 or edge_collection.count < 1:
        return

    try:
        fillets = component.features.filletFeatures
        fillet_input = fillets.createInput()
        fillet_input.addConstantRadiusEdgeSet(
            edge_collection,
            value_mm(radius_mm),
            True,
        )
        fillets.add(fillet_input)
    except Exception as exc:
        warning_log.append(f"{label} fillet skipped for stability ({exc}).")


def add_equal_distance_chamfer(component, edge_collection, distance_mm, warning_log, label):
    """Apply a chamfer and warn instead of failing if Fusion rejects it."""
    if distance_mm <= 0 or edge_collection.count < 1:
        return

    try:
        chamfers = component.features.chamferFeatures
        chamfer_input = chamfers.createInput2()
        chamfer_input.chamferEdgeSets.addEqualDistanceChamferEdgeSet(
            edge_collection,
            value_mm(distance_mm),
            True,
        )
        chamfers.add(chamfer_input)
    except Exception as exc:
        warning_log.append(f"{label} chamfer skipped for stability ({exc}).")


def create_base_plate(component, warning_log):
    """Sketch and extrude the rectangular base plate upward from Z=0."""
    sketch = component.sketches.add(component.xYConstructionPlane)
    sketch.name = "BASE_PLATE_SKETCH"
    draw_centered_rectangle(sketch, plate_length, plate_width)

    extrudes = component.features.extrudeFeatures
    extrude_input = extrudes.createInput(
        first_profile(sketch),
        adsk.fusion.FeatureOperations.NewBodyFeatureOperation,
    )
    extrude_input.setDistanceExtent(False, value_mm(plate_height))
    feature = extrudes.add(extrude_input)

    body = feature.bodies.item(0)
    body.name = body_name
    return body


def apply_external_edge_treatment(component, body, warning_log):
    """Soften external base edges before internal well cuts exist."""
    vertical_edges = collect_edges(body, edge_on_outer_corner)
    add_constant_fillet(
        component,
        vertical_edges,
        outer_edge_fillet,
        warning_log,
        "Outer vertical edge",
    )

    if component.bRepBodies.count > 0:
        body = component.bRepBodies.item(0)
    top_edges = collect_edges(
        body,
        lambda edge: edge_on_external_perimeter_plane(edge, plate_height),
    )
    add_equal_distance_chamfer(
        component,
        top_edges,
        outer_edge_chamfer,
        warning_log,
        "Top perimeter",
    )

    if component.bRepBodies.count > 0:
        body = component.bRepBodies.item(0)
    bottom_edges = collect_edges(
        body,
        lambda edge: edge_on_external_perimeter_plane(edge, 0.0),
    )
    add_equal_distance_chamfer(
        component,
        bottom_edges,
        outer_edge_chamfer,
        warning_log,
        "Bottom perimeter",
    )


def cut_single_circular_blind_feature(component, plane, x_mm, y_mm, diameter_mm, depth_mm, name):
    """Create one circular blind cut from the top plane downward."""
    sketch = component.sketches.add(plane)
    sketch.name = name

    circles = sketch.sketchCurves.sketchCircles
    circles.addByCenterRadius(make_point(x_mm, y_mm), mm(diameter_mm / 2.0))

    cut_input = component.features.extrudeFeatures.createInput(
        first_profile(sketch),
        adsk.fusion.FeatureOperations.CutFeatureOperation,
    )
    cut_input.setDistanceExtent(False, value_mm(-depth_mm))
    return component.features.extrudeFeatures.add(cut_input)


def cut_main_wells(component, top_plane):
    """Cut the full-depth blind wells."""
    for index, (x, y) in enumerate(hole_positions, start=1):
        cut_single_circular_blind_feature(
            component,
            top_plane,
            x,
            y,
            hole_diameter,
            hole_depth,
            f"MAIN_WELL_{index:02d}_SKETCH",
        )


def cut_top_rims(component, top_plane):
    """Cut shallow top counterbores around each well."""
    for index, (x, y) in enumerate(hole_positions, start=1):
        cut_single_circular_blind_feature(
            component,
            top_plane,
            x,
            y,
            top_rim_diameter,
            top_rim_depth,
            f"TOP_RIM_{index:02d}_SKETCH",
        )


def curve_radius_mm(edge):
    """Return circular edge radius in mm when available."""
    try:
        geometry = edge.geometry
        if hasattr(geometry, "radius"):
            return geometry.radius * 10.0
    except Exception:
        return None
    return None


def apply_well_entry_chamfer(component, warning_log):
    """Apply a tiny chamfer to top counterbore entry edges if selection is stable."""
    if well_entry_chamfer <= 0:
        return

    if component.bRepBodies.count < 1:
        return

    body = component.bRepBodies.item(0)
    edge_collection = adsk.core.ObjectCollection.create()
    target_radius = top_rim_diameter / 2.0

    for edge in body.edges:
        box = edge.boundingBox
        on_top_plane = (
            close_cm(box.minPoint.z, mm(plate_height), 0.08)
            and close_cm(box.maxPoint.z, mm(plate_height), 0.08)
        )
        if not on_top_plane:
            continue

        radius = curve_radius_mm(edge)
        if radius is not None and abs(radius - target_radius) <= 0.08:
            edge_collection.add(edge)

    if edge_collection.count < 1:
        warning_log.append(
            "Well entry chamfer skipped; no top rim edges found. "
            "The counterbore still provides a clean entrance."
        )
        return

    add_equal_distance_chamfer(
        component,
        edge_collection,
        well_entry_chamfer,
        warning_log,
        "Well entry",
    )


# ---------------------------------------------------------------------------
# Side-face text helpers
# ---------------------------------------------------------------------------

def largest_side_face(body, axis, value_mm_axis, span_axis, span_min_mm, name):
    """Return largest planar side face matching an axis coordinate."""
    if body is None:
        raise ValueError(f"Cannot find {name} label face because target body is None.")

    best_face = None
    best_area = 0.0

    for face in body.faces:
        box = face.boundingBox
        if axis == "x":
            on_plane = (
                close_cm(box.minPoint.x, mm(value_mm_axis), 0.15)
                and close_cm(box.maxPoint.x, mm(value_mm_axis), 0.15)
            )
            span = (box.maxPoint.y - box.minPoint.y) * 10.0
        else:
            on_plane = (
                close_cm(box.minPoint.y, mm(value_mm_axis), 0.15)
                and close_cm(box.maxPoint.y, mm(value_mm_axis), 0.15)
            )
            span = (box.maxPoint.x - box.minPoint.x) * 10.0

        if not on_plane:
            continue

        z_span = (box.maxPoint.z - box.minPoint.z) * 10.0
        if span < span_axis * 0.5 or z_span < span_min_mm:
            continue

        if face.area > best_area:
            best_face = face
            best_area = face.area

    if best_face is None:
        raise RuntimeError(f"Could not find a planar {name} side face for label engraving.")

    return best_face


def front_text_face(body):
    return largest_side_face(
        body,
        "y",
        -plate_width / 2.0,
        plate_length,
        plate_height * 0.4,
        "front",
    )


def back_text_face(body):
    return largest_side_face(
        body,
        "y",
        plate_width / 2.0,
        plate_length,
        plate_height * 0.4,
        "back",
    )


def right_text_face(body):
    return largest_side_face(
        body,
        "x",
        plate_length / 2.0,
        plate_width,
        plate_height * 0.4,
        "right",
    )


def opposite_short_text_face(body):
    return largest_side_face(
        body,
        "x",
        -plate_length / 2.0,
        plate_width,
        plate_height * 0.4,
        "left",
    )


def fusion_text_literal(text):
    """Quote text for newer Fusion sketch-text expression syntax."""
    escaped = text.replace("\\", "\\\\").replace("'", "\\'")
    return f"'{escaped}'"


def create_sketch_text_input(sketch_texts, text, text_height_mm):
    """Create a SketchTextInput across current and older Fusion API versions."""
    try:
        if hasattr(sketch_texts, "createInput3"):
            return sketch_texts.createInput3(
                fusion_text_literal(text),
                value_mm(text_height_mm),
            )
    except Exception:
        pass
    return sketch_texts.createInput2(text, mm(text_height_mm))


def hide_label_sketch(sketch):
    """Hide label sketch geometry after the solid engraving cut is created."""
    if not hide_label_sketches_after_cut:
        return

    try:
        sketch.areProfilesShown = False
    except Exception:
        pass

    try:
        sketch.isLightBulbOn = False
    except Exception:
        pass


def text_box_points_on_long_side(sketch, x_mm, y_mm, z_mm, text, size_mm):
    """Return sketch-local text box points for long-side X/Z text."""
    text_width, text_height = approximate_text_size(text, size_mm)
    box_width = text_width + 2.0
    box_height = text_height + 1.5
    corner_a = sketch.modelToSketchSpace(
        make_point(x_mm - box_width / 2.0, y_mm, z_mm - box_height / 2.0)
    )
    corner_b = sketch.modelToSketchSpace(
        make_point(x_mm + box_width / 2.0, y_mm, z_mm + box_height / 2.0)
    )
    return corner_a, corner_b


def text_box_points_on_short_side(sketch, x_mm, y_mm, z_mm, text, size_mm):
    """Return sketch-local text box points for short-side Y/Z text."""
    text_width, text_height = approximate_text_size(text, size_mm)
    box_width = text_width + 2.0
    box_height = text_height + 1.5
    corner_a = sketch.modelToSketchSpace(
        make_point(x_mm, y_mm - box_width / 2.0, z_mm - box_height / 2.0)
    )
    corner_b = sketch.modelToSketchSpace(
        make_point(x_mm, y_mm + box_width / 2.0, z_mm + box_height / 2.0)
    )
    return corner_a, corner_b


def add_native_text_cut(
    component,
    body,
    sketch,
    sketch_name,
    feature_name,
    text,
    corner_a,
    corner_b,
    flip_horizontal,
    flip_vertical,
    cut_direction,
):
    """Engrave one label by cutting native Fusion SketchText directly."""
    if body is None:
        raise ValueError(f"Cannot engrave '{text}' because target body is None.")

    sketch.name = sketch_name

    text_input = create_sketch_text_input(sketch.sketchTexts, text, side_label_size)
    text_input.fontName = side_label_font
    text_input.isHorizontalFlip = flip_horizontal
    text_input.isVerticalFlip = flip_vertical
    text_input.setAsMultiLine(
        corner_a,
        corner_b,
        adsk.core.HorizontalAlignments.CenterHorizontalAlignment,
        adsk.core.VerticalAlignments.MiddleVerticalAlignment,
        0,
    )

    sketch_text = sketch.sketchTexts.add(text_input)
    if sketch_text is None:
        raise RuntimeError(f"Label '{text}' could not create SketchText.")

    cut_input = component.features.extrudeFeatures.createInput(
        sketch_text,
        adsk.fusion.FeatureOperations.CutFeatureOperation,
    )
    cut_input.setDistanceExtent(False, value_mm(side_label_depth * cut_direction))
    feature = component.features.extrudeFeatures.add(cut_input)
    feature.name = feature_name
    hide_label_sketch(sketch)
    return feature


def add_front_column_label_features(component, body):
    """Engrave front-side column labels in physical display order."""
    if not add_front_column_labels:
        return False

    if component.bRepBodies.count > 0:
        body = component.bRepBodies.item(0)

    face = front_text_face(body)
    z = front_label_effective_z()
    y = -plate_width / 2.0
    for text, x in front_label_positions():
        temp_sketch = component.sketches.add(face)
        corner_a, corner_b = text_box_points_on_long_side(
            temp_sketch,
            x,
            y,
            z,
            text,
            side_label_size,
        )
        add_native_text_cut(
            component,
            body,
            temp_sketch,
            f"FRONT_COLUMN_{text}_SKETCH",
            f"FRONT_COLUMN_{text}_CUT",
            text,
            corner_a,
            corner_b,
            front_text_flip_horizontal,
            front_text_flip_vertical,
            front_text_cut_direction,
        )

    return True


def add_row_label_features(component, body):
    """Engrave right-side row labels A through F."""
    if not add_row_labels:
        return False

    if component.bRepBodies.count > 0:
        body = component.bRepBodies.item(0)

    face = right_text_face(body)
    z = right_label_effective_z()
    x = plate_length / 2.0
    for text, y in row_label_positions():
        temp_sketch = component.sketches.add(face)
        corner_a, corner_b = text_box_points_on_short_side(
            temp_sketch,
            x,
            y,
            z,
            text,
            side_label_size,
        )
        add_native_text_cut(
            component,
            body,
            temp_sketch,
            f"RIGHT_ROW_{text}_SKETCH",
            f"RIGHT_ROW_{text}_CUT",
            text,
            corner_a,
            corner_b,
            right_text_flip_horizontal,
            right_text_flip_vertical,
            right_text_cut_direction,
        )

    return True


def add_plate_id_label_feature(component, body):
    """Engrave the plate ID on the long side opposite the front labels."""
    if not add_plate_id_label:
        return False

    if component.bRepBodies.count > 0:
        body = component.bRepBodies.item(0)

    face = back_text_face(body)
    z = back_label_effective_z()
    y = plate_width / 2.0
    temp_sketch = component.sketches.add(face)
    corner_a, corner_b = text_box_points_on_long_side(
        temp_sketch,
        plate_id_position(),
        y,
        z,
        plate_id_text,
        side_label_size,
    )
    add_native_text_cut(
        component,
        body,
        temp_sketch,
        "BACK_PLATE_ID_SKETCH",
        "BACK_PLATE_ID_CUT",
        plate_id_text,
        corner_a,
        corner_b,
        back_text_flip_horizontal,
        back_text_flip_vertical,
        back_text_cut_direction,
    )
    return True


def add_opposite_short_side_label_feature(component, body):
    """Optionally engrave text on the short side opposite the row labels."""
    if opposite_short_side_text == "":
        return True

    if component.bRepBodies.count > 0:
        body = component.bRepBodies.item(0)

    face = opposite_short_text_face(body)
    z = opposite_short_label_effective_z()
    x = -plate_length / 2.0
    temp_sketch = component.sketches.add(face)
    corner_a, corner_b = text_box_points_on_short_side(
        temp_sketch,
        x,
        opposite_short_side_position(),
        z,
        opposite_short_side_text,
        side_label_size,
    )
    add_native_text_cut(
        component,
        body,
        temp_sketch,
        "OPPOSITE_SHORT_SIDE_LABEL_SKETCH",
        "OPPOSITE_SHORT_SIDE_LABEL_CUT",
        opposite_short_side_text,
        corner_a,
        corner_b,
        opposite_short_text_flip_horizontal,
        opposite_short_text_flip_vertical,
        opposite_short_text_cut_direction,
    )
    return True


# ---------------------------------------------------------------------------
# Build and summary
# ---------------------------------------------------------------------------

def build_model(root_component, warning_log):
    """Build the complete 48-well holder plate in Fusion."""
    component = create_component(root_component, component_name)

    body = create_base_plate(component, warning_log)
    apply_external_edge_treatment(component, body, warning_log)

    top_plane = create_xy_offset_plane(component, plate_height, "WELL_TOP_PLANE")
    cut_main_wells(component, top_plane)
    cut_top_rims(component, top_plane)
    apply_well_entry_chamfer(component, warning_log)

    front_labels_added = add_front_column_label_features(component, body)
    row_labels_added = add_row_label_features(component, body)
    plate_id_added = add_plate_id_label_feature(component, body)
    opposite_short_label_added = add_opposite_short_side_label_feature(component, body)
    labels_added = (
        front_labels_added
        and row_labels_added
        and plate_id_added
        and opposite_short_label_added
    )

    return component, labels_added


def format_hole_positions(limit=12):
    """Return a compact readable representation of generated well centres."""
    shown = ", ".join(f"({x:.1f}, {y:.1f})" for x, y in hole_positions[:limit])
    if len(hole_positions) > limit:
        shown += f", ... {len(hole_positions)} total"
    return shown


def format_front_label_positions():
    return "\n".join(
        f"x = {x:.2f} mm -> {text}, z = {front_label_effective_z():.2f} mm"
        for text, x in front_label_positions()
    )


def format_row_label_positions():
    return "\n".join(
        f"y = {y:.2f} mm -> {text}, z = {right_label_effective_z():.2f} mm"
        for text, y in row_label_positions()
    )


def format_opposite_short_side_summary():
    if opposite_short_side_text == "":
        return "Opposite short-side text: none; side left flat"

    return (
        f'Opposite short-side text: "{opposite_short_side_text}" on left short side; '
        f"size = {side_label_size:.2f} mm; depth = {side_label_depth:.2f} mm"
    )


def model_summary(warning_log, labels_added):
    """Return a short summary for Fusion's message box."""
    warnings_out = print_relevant_warnings() + warning_log

    summary = (
        f"Version: {version}\n\n"
        f"Plate: {plate_length:.2f} x {plate_width:.2f} x {plate_height:.2f} mm\n"
        f"JSON footprint: {json_x_dimension:.2f} x {json_y_dimension:.2f} mm\n"
        f"Well grid: 8 x 6, {len(hole_positions)} wells\n"
        f"JSON well diameter: {json_well_diameter:.2f} mm\n"
        f"Holder hole diameter: {hole_diameter:.2f} mm\n"
        f"Hole depth: {hole_depth:.2f} mm\n"
        f"Top rim diameter/depth: {top_rim_diameter:.2f} / {top_rim_depth:.2f} mm\n"
        f"Total insert clearance: {total_insert_clearance():.2f} mm\n"
        f"Radial insert clearance: {radial_insert_clearance():.2f} mm\n"
        f"Bottom thickness: {bottom_thickness():.2f} mm\n"
        f"X/Y spacing: {x_spacing:.2f} / {y_spacing:.2f} mm\n"
        f"Main wall thickness: {main_wall_thickness():.2f} mm\n"
        f"Top rim-to-rim thickness: {visual_rim_to_rim_thickness():.2f} mm\n"
        f"Outer edge fillet/chamfer: {outer_edge_fillet:.2f} / {outer_edge_chamfer:.2f} mm\n"
        f"Hole positions: {format_hole_positions()}\n\n"
        f"All side labels added: {labels_added}\n"
        "Front long side: left to right = 8, 7, 6, 5, 4, 3, 2, 1\n"
        f"Front column label mapping:\n{format_front_label_positions()}\n"
        "Right short side: upper row = A, lower row = F\n"
        f"Right row label mapping:\n{format_row_label_positions()}\n"
        f"Opposite long side: centre = {plate_id_text}\n"
        f"{format_opposite_short_side_summary()}\n"
        f"Text engraving mode: native SketchText filled glyph cut\n"
        f"Side label size/depth: {side_label_size:.2f} / {side_label_depth:.2f} mm\n"
        f"Component/body: {component_name} / {body_name}\n"
        f"Reserved export filenames: {stl_filename}, {step_filename}"
    )

    if warnings_out:
        summary += "\n\nWarnings:\n- " + "\n- ".join(warnings_out)

    return summary


# ---------------------------------------------------------------------------
# Fusion entry points
# ---------------------------------------------------------------------------

def run(context):
    """Fusion calls this when the script is run from the Scripts dialog."""
    ui = None
    warning_log = []

    try:
        validate_parameters()

        app = adsk.core.Application.get()
        ui = app.userInterface

        app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        design = adsk.fusion.Design.cast(app.activeProduct)

        try:
            design.unitsManager.defaultLengthUnits = "mm"
        except Exception:
            pass

        _, labels_added = build_model(design.rootComponent, warning_log)
        if strict_text and not labels_added:
            raise RuntimeError("One or more side labels were not cut.")

        ui.messageBox(model_summary(warning_log, labels_added))

    except Exception:
        if ui:
            ui.messageBox("Script failed:\n\n{}".format(traceback.format_exc()))
        raise


def stop(context):
    """Fusion calls this when the script is stopped from the Scripts dialog."""
    pass
