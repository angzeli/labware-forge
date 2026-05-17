"""Fusion 360 script for a 48-position 5 mm NMR tube rack.

How to run in Autodesk Fusion 360:
1. Open Fusion 360.
2. Go to Utilities > Add-ins > Scripts and Add-ins.
3. Select the Scripts tab.
4. Click the green plus/add button and choose the folder containing this file.
5. Select this script and click Run.

The rack embeds the exact XY well positions extracted from the Opentrons
greenaway_48_wellplate_3750ul.json labware definition, re-centered around the
Fusion model origin. No external JSON file is required at runtime.

Side labels are engraved into the upper vertical side walls:
- Column labels 1-8 on one long side.
- Row labels A-F on one short side.
- Angze centred on the opposite long side.
"""

import traceback

import adsk.core
import adsk.fusion


# ---------------------------------------------------------------------------
# Parameters
# ---------------------------------------------------------------------------

version = "v1.0-48-well-nmr-rack"

labware_source_name = "greenaway_48_wellplate_3750ul.json"

# Extracted from greenaway_48_wellplate_3750ul.json. Embedding these values
# makes the Fusion script portable and independent of the Opentrons repository.
labware_x_dimension = 127.38
labware_y_dimension = 85.28
labware_rows = ("A", "B", "C", "D", "E", "F")
labware_cols = (1, 2, 3, 4, 5, 6, 7, 8)
labware_col_x_positions = (18.55, 31.55, 44.55, 57.55, 70.55, 83.55, 96.55, 109.55)
labware_row_y_positions = {
    "A": 75.23,
    "B": 62.23,
    "C": 49.23,
    "D": 36.23,
    "E": 23.23,
    "F": 10.23,
}

# NMR tube parameters. 8 inch compatibility also covers 7 inch tubes.
nmr_tube_diameter = 5.0
nmr_tube_length = 203.2

# Hole/seat clearance. 5.8 mm gives 0.8 mm total clearance for 5 mm tubes.
guide_hole_diameter = 5.8
lower_seat_diameter = 6.4
lower_seat_depth = 3.0

# Two-deck rack geometry.
bottom_deck_thickness = 8.0
top_plate_bottom_z = 150.0
top_plate_thickness = 8.0
rack_height = top_plate_bottom_z + top_plate_thickness

# Structural supports stay inside the JSON footprint.
corner_post_size = 8.0
long_side_rail_thickness = 4.0
add_mid_height_braces = True
mid_height_brace_center_z = 79.0
mid_height_brace_height = 6.0
mid_height_brace_depth = 2.0

# Optional construction bodies for visual clearance checking.
show_tube_placeholders = False

# Engraved upper side-wall labels.
add_column_labels = True
add_row_labels = True
add_owner_label = True

column_labels = ("1", "2", "3", "4", "5", "6", "7", "8")
row_labels = ("A", "B", "C", "D", "E", "F")
owner_label_text = "Angze"

side_label_font = "Arial"
index_label_size = 5.0
owner_label_size = 5.0
side_label_depth = 0.6

# All labels are placed at the upper guide-plate side-wall height, not halfway
# down the tall rack.
upper_side_label_z = top_plate_bottom_z + top_plate_thickness / 2.0

front_text_cut_direction = -1
right_text_cut_direction = -1
back_text_cut_direction = -1

front_text_rotation_deg = 180
right_side_text_rotation_deg = 180
back_side_text_rotation_deg = 180

# Same orientation convention as the existing plate scripts: 180 degrees is
# represented by leaving both Fusion text flips false.
front_text_flip_horizontal = (front_text_rotation_deg % 360) == 0
front_text_flip_vertical = (front_text_rotation_deg % 360) == 0
right_text_flip_horizontal = (right_side_text_rotation_deg % 360) == 0
right_text_flip_vertical = (right_side_text_rotation_deg % 360) == 0
back_text_flip_horizontal = (back_side_text_rotation_deg % 360) == 0
back_text_flip_vertical = (back_side_text_rotation_deg % 360) == 0

hide_label_sketches_after_cut = True

component_name = "NMR_RACK_48_WELL_JSON_EXACT"
body_name = "nmr_rack_48_well_body"


# ---------------------------------------------------------------------------
# Unit helpers
# ---------------------------------------------------------------------------

def mm(value):
    """Convert millimetres to Fusion internal centimetres for coordinates."""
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
# Embedded labware layout and derived dimensions
# ---------------------------------------------------------------------------

def load_labware_definition():
    """Return the embedded Opentrons-derived 48-well layout."""
    rack_length = labware_x_dimension
    rack_width = labware_y_dimension
    positions = []
    for row in labware_rows:
        json_y = labware_row_y_positions[row]
        for col, json_x in zip(labware_cols, labware_col_x_positions):
            positions.append(
                {
                    "name": f"{row}{col}",
                    "row": row,
                    "col": col,
                    "json_x": json_x,
                    "json_y": json_y,
                    "x": json_x - rack_length / 2.0,
                    "y": json_y - rack_width / 2.0,
                }
            )

    return {
        "source": labware_source_name,
        "rack_length": rack_length,
        "rack_width": rack_width,
        "positions": positions,
        "rows": list(labware_rows),
        "cols": list(labware_cols),
    }


def tube_tip_z():
    """Return the Z coordinate where the tube tip sits in the lower seat."""
    return bottom_deck_thickness - lower_seat_depth


def tube_top_z():
    """Return the Z coordinate of the top of an 8 inch tube in the rack."""
    return tube_tip_z() + nmr_tube_length


def tube_exposed_height():
    """Return tube height above the top guide plate."""
    return tube_top_z() - rack_height


def support_span():
    """Return support span from the lower seat bottom to the top guide surface."""
    return rack_height - tube_tip_z()


def positive_deltas(values):
    values = sorted(set(round(value, 6) for value in values))
    return [
        values[index + 1] - values[index]
        for index in range(len(values) - 1)
        if values[index + 1] - values[index] > 0
    ]


def minimum_pitch(positions):
    x_deltas = positive_deltas([item["json_x"] for item in positions])
    y_deltas = positive_deltas([item["json_y"] for item in positions])
    return min(x_deltas + y_deltas)


def guide_hole_wall_thickness(positions):
    return minimum_pitch(positions) - guide_hole_diameter


def lower_seat_wall_thickness(positions):
    return minimum_pitch(positions) - lower_seat_diameter


def column_label_positions(labware):
    """Return column label text and centred X positions."""
    return [
        (label, x - labware["rack_length"] / 2.0)
        for label, x in zip(column_labels, labware_col_x_positions)
    ]


def row_label_positions(labware):
    """Return row label text and centred Y positions."""
    return [
        (label, labware_row_y_positions[label] - labware["rack_width"] / 2.0)
        for label in row_labels
    ]


def approximate_text_size(text, size):
    """Approximate label dimensions for validation and Fusion text boxes."""
    width = max(size * 0.65 * len(text), size * 0.55)
    height = size * 0.75
    return width, height


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

def validate_parameters(labware):
    """Raise errors for invalid or impossible geometry."""
    positions = labware["positions"]
    rows = labware["rows"]
    cols = labware["cols"]
    rack_length = labware["rack_length"]
    rack_width = labware["rack_width"]

    if len(positions) != 48:
        raise ValueError(f"Expected 48 wells, found {len(positions)}.")
    if len(rows) != 6 or len(cols) != 8:
        raise ValueError(f"Expected a 6 x 8 layout, found {len(rows)} x {len(cols)}.")

    dimensions = [
        nmr_tube_diameter,
        nmr_tube_length,
        guide_hole_diameter,
        lower_seat_diameter,
        lower_seat_depth,
        bottom_deck_thickness,
        top_plate_bottom_z,
        top_plate_thickness,
        rack_height,
        corner_post_size,
        long_side_rail_thickness,
    ]
    if any(value <= 0 for value in dimensions):
        raise ValueError("All rack and tube dimensions must be positive.")

    if guide_hole_diameter <= nmr_tube_diameter:
        raise ValueError("guide_hole_diameter must be larger than nmr_tube_diameter.")
    if lower_seat_diameter <= nmr_tube_diameter:
        raise ValueError("lower_seat_diameter must be larger than nmr_tube_diameter.")
    if lower_seat_depth >= bottom_deck_thickness:
        raise ValueError("lower_seat_depth must be less than bottom_deck_thickness.")
    if rack_height != top_plate_bottom_z + top_plate_thickness:
        raise ValueError("rack_height must equal top_plate_bottom_z + top_plate_thickness.")

    half_length = rack_length / 2.0
    half_width = rack_width / 2.0
    max_radius = max(guide_hole_diameter, lower_seat_diameter) / 2.0
    for item in positions:
        if abs(item["x"]) + max_radius >= half_length:
            raise ValueError(f"{item['name']} is too close to the X edge.")
        if abs(item["y"]) + max_radius >= half_width:
            raise ValueError(f"{item['name']} is too close to the Y edge.")

    if guide_hole_wall_thickness(positions) < 1.0:
        raise ValueError("Guide-hole wall thickness is below 1.0 mm.")
    if lower_seat_wall_thickness(positions) < 1.0:
        raise ValueError("Lower-seat wall thickness is below 1.0 mm.")
    if tube_exposed_height() < 30.0:
        raise ValueError("Tube exposed height above the top plate is below 30 mm.")

    if len(column_labels) != len(cols):
        raise ValueError("column_labels must contain exactly eight labels.")
    if len(row_labels) != len(rows):
        raise ValueError("row_labels must contain exactly six labels.")
    if index_label_size <= 0 or owner_label_size <= 0 or side_label_depth <= 0:
        raise ValueError("Text sizes and engraving depth must be positive.")
    if upper_side_label_z <= top_plate_bottom_z or upper_side_label_z >= rack_height:
        raise ValueError("upper_side_label_z must sit inside the top guide plate height.")

    if add_mid_height_braces:
        inner_edge = half_width - long_side_rail_thickness - mid_height_brace_depth
        max_tube_y = max(abs(item["y"]) for item in positions) + guide_hole_diameter / 2.0
        if inner_edge - max_tube_y < 1.0:
            raise ValueError("Mid-height braces are too close to the outer tube rows.")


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


def create_offset_plane(component, z_mm, name):
    """Create a sketch plane parallel to XY at z_mm."""
    if abs(z_mm) < 1e-9:
        return component.xYConstructionPlane

    planes = component.constructionPlanes
    plane_input = planes.createInput()
    plane_input.setByOffset(component.xYConstructionPlane, value_mm(z_mm))
    plane = planes.add(plane_input)
    plane.name = name
    return plane


def draw_rectangle_xy(sketch, x_min, x_max, y_min, y_max):
    """Draw one closed XY rectangle on the active sketch."""
    lines = sketch.sketchCurves.sketchLines
    p1 = make_point(x_min, y_min)
    p2 = make_point(x_max, y_min)
    p3 = make_point(x_max, y_max)
    p4 = make_point(x_min, y_max)
    lines.addByTwoPoints(p1, p2)
    lines.addByTwoPoints(p2, p3)
    lines.addByTwoPoints(p3, p4)
    lines.addByTwoPoints(p4, p1)


def profile_collection(sketch):
    """Return all closed profiles in a sketch as a Fusion ObjectCollection."""
    if sketch.profiles.count < 1:
        raise RuntimeError(f"No closed profiles found in sketch '{sketch.name}'.")
    profiles = adsk.core.ObjectCollection.create()
    for index in range(sketch.profiles.count):
        profiles.add(sketch.profiles.item(index))
    return profiles


def add_rectangular_prisms(component, rectangles, z_start, height, operation, name):
    """Create one extrude feature from one or more XY rectangles."""
    plane = create_offset_plane(component, z_start, f"{name}_PLANE")
    sketch = component.sketches.add(plane)
    sketch.name = f"{name}_SKETCH"

    for x_min, x_max, y_min, y_max in rectangles:
        draw_rectangle_xy(sketch, x_min, x_max, y_min, y_max)

    extrudes = component.features.extrudeFeatures
    extrude_input = extrudes.createInput(profile_collection(sketch), operation)
    extrude_input.setDistanceExtent(False, value_mm(height))
    feature = extrudes.add(extrude_input)
    feature.name = name
    return feature


def add_circles(sketch, positions, diameter):
    """Draw one circle at each JSON-derived rack position."""
    circles = sketch.sketchCurves.sketchCircles
    radius = diameter / 2.0
    for item in positions:
        circles.addByCenterRadius(make_point(item["x"], item["y"]), mm(radius))


def cut_circular_profiles(component, plane, positions, diameter, depth, name, warning_log):
    """Cut all circular profiles in one feature, falling back if Fusion rejects it."""
    sketch = component.sketches.add(plane)
    sketch.name = f"{name}_SKETCH"
    add_circles(sketch, positions, diameter)

    profiles = profile_collection(sketch)
    extrudes = component.features.extrudeFeatures

    try:
        cut_input = extrudes.createInput(
            profiles,
            adsk.fusion.FeatureOperations.CutFeatureOperation,
        )
        cut_input.setDistanceExtent(False, value_mm(depth))
        feature = extrudes.add(cut_input)
        feature.name = name
        return True
    except Exception as exc:
        warning_log.append(
            f"{name} batched cut failed; falling back to per-profile cuts ({exc})."
        )

    for index in range(profiles.count):
        cut_input = extrudes.createInput(
            profiles.item(index),
            adsk.fusion.FeatureOperations.CutFeatureOperation,
        )
        cut_input.setDistanceExtent(False, value_mm(depth))
        feature = extrudes.add(cut_input)
        feature.name = f"{name}_{index + 1:02d}"

    return False


# ---------------------------------------------------------------------------
# Side-label text helpers
# ---------------------------------------------------------------------------

def largest_side_face(body, axis, value_mm_axis, span_axis, span_min_mm, name):
    """Return the largest planar side face matching an X or Y coordinate."""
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


def front_text_face(body, labware):
    """Return the long side face used for column labels."""
    return largest_side_face(
        body,
        "y",
        -labware["rack_width"] / 2.0,
        labware["rack_length"],
        top_plate_thickness * 0.5,
        "front",
    )


def back_text_face(body, labware):
    """Return the opposite long side face used for the owner label."""
    return largest_side_face(
        body,
        "y",
        labware["rack_width"] / 2.0,
        labware["rack_length"],
        top_plate_thickness * 0.5,
        "back",
    )


def right_text_face(body, labware):
    """Return the short side face used for row labels."""
    return largest_side_face(
        body,
        "x",
        labware["rack_length"] / 2.0,
        labware["rack_width"],
        top_plate_thickness * 0.5,
        "right",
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
    size,
    depth,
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

    text_input = create_sketch_text_input(sketch.sketchTexts, text, size)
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

    last_error = None
    for direction in (cut_direction, -cut_direction):
        try:
            cut_input = component.features.extrudeFeatures.createInput(
                sketch_text,
                adsk.fusion.FeatureOperations.CutFeatureOperation,
            )
            cut_input.setDistanceExtent(False, value_mm(depth * direction))
            feature = component.features.extrudeFeatures.add(cut_input)
            feature.name = feature_name
            hide_label_sketch(sketch)
            return feature
        except Exception as exc:
            last_error = exc

    raise RuntimeError(f"Label '{text}' could not be engraved: {last_error}")


def add_column_label_features(component, body, labware):
    """Engrave column labels 1-8 on the upper long side wall."""
    if not add_column_labels:
        return False

    if component.bRepBodies.count > 0:
        body = component.bRepBodies.item(0)

    face = front_text_face(body, labware)
    y = -labware["rack_width"] / 2.0
    for text, x in column_label_positions(labware):
        sketch = component.sketches.add(face)
        corner_a, corner_b = text_box_points_on_long_side(
            sketch,
            x,
            y,
            upper_side_label_z,
            text,
            index_label_size,
        )
        add_native_text_cut(
            component,
            body,
            sketch,
            f"FRONT_COLUMN_{text}_SKETCH",
            f"FRONT_COLUMN_{text}_CUT",
            text,
            index_label_size,
            side_label_depth,
            corner_a,
            corner_b,
            front_text_flip_horizontal,
            front_text_flip_vertical,
            front_text_cut_direction,
        )

    return True


def add_row_label_features(component, body, labware):
    """Engrave row labels A-F on the upper short side wall."""
    if not add_row_labels:
        return False

    if component.bRepBodies.count > 0:
        body = component.bRepBodies.item(0)

    face = right_text_face(body, labware)
    x = labware["rack_length"] / 2.0
    for text, y in row_label_positions(labware):
        sketch = component.sketches.add(face)
        corner_a, corner_b = text_box_points_on_short_side(
            sketch,
            x,
            y,
            upper_side_label_z,
            text,
            index_label_size,
        )
        add_native_text_cut(
            component,
            body,
            sketch,
            f"RIGHT_ROW_{text}_SKETCH",
            f"RIGHT_ROW_{text}_CUT",
            text,
            index_label_size,
            side_label_depth,
            corner_a,
            corner_b,
            right_text_flip_horizontal,
            right_text_flip_vertical,
            right_text_cut_direction,
        )

    return True


def add_owner_label_feature(component, body, labware):
    """Engrave Angze on the upper opposite long side wall."""
    if not add_owner_label:
        return False

    if component.bRepBodies.count > 0:
        body = component.bRepBodies.item(0)

    face = back_text_face(body, labware)
    y = labware["rack_width"] / 2.0
    sketch = component.sketches.add(face)
    corner_a, corner_b = text_box_points_on_long_side(
        sketch,
        0.0,
        y,
        upper_side_label_z,
        owner_label_text,
        owner_label_size,
    )
    add_native_text_cut(
        component,
        body,
        sketch,
        "BACK_OWNER_LABEL_SKETCH",
        "BACK_OWNER_LABEL_CUT",
        owner_label_text,
        owner_label_size,
        side_label_depth,
        corner_a,
        corner_b,
        back_text_flip_horizontal,
        back_text_flip_vertical,
        back_text_cut_direction,
    )
    return True


# ---------------------------------------------------------------------------
# Rack construction
# ---------------------------------------------------------------------------

def add_bottom_deck(component, labware):
    """Create the full lower support deck."""
    half_length = labware["rack_length"] / 2.0
    half_width = labware["rack_width"] / 2.0
    feature = add_rectangular_prisms(
        component,
        [(-half_length, half_length, -half_width, half_width)],
        0.0,
        bottom_deck_thickness,
        adsk.fusion.FeatureOperations.NewBodyFeatureOperation,
        "BOTTOM_DECK",
    )
    body = feature.bodies.item(0)
    body.name = body_name
    return body


def add_vertical_supports(component, labware):
    """Add corner posts and continuous long-side vertical rails."""
    half_length = labware["rack_length"] / 2.0
    half_width = labware["rack_width"] / 2.0
    post = corner_post_size
    rail = long_side_rail_thickness

    post_rectangles = [
        (-half_length, -half_length + post, -half_width, -half_width + post),
        (half_length - post, half_length, -half_width, -half_width + post),
        (-half_length, -half_length + post, half_width - post, half_width),
        (half_length - post, half_length, half_width - post, half_width),
    ]
    add_rectangular_prisms(
        component,
        post_rectangles,
        0.0,
        rack_height,
        adsk.fusion.FeatureOperations.JoinFeatureOperation,
        "CORNER_POSTS",
    )

    rail_rectangles = [
        (-half_length + post, half_length - post, -half_width, -half_width + rail),
        (-half_length + post, half_length - post, half_width - rail, half_width),
    ]
    add_rectangular_prisms(
        component,
        rail_rectangles,
        0.0,
        rack_height,
        adsk.fusion.FeatureOperations.JoinFeatureOperation,
        "LONG_SIDE_VERTICAL_RAILS",
    )


def add_mid_height_long_braces(component, labware):
    """Optionally thicken the long side rails near mid-height for stiffness."""
    if not add_mid_height_braces:
        return

    half_length = labware["rack_length"] / 2.0
    half_width = labware["rack_width"] / 2.0
    x_min = -half_length + corner_post_size
    x_max = half_length - corner_post_size
    z_start = mid_height_brace_center_z - mid_height_brace_height / 2.0

    rectangles = [
        (
            x_min,
            x_max,
            -half_width + long_side_rail_thickness,
            -half_width + long_side_rail_thickness + mid_height_brace_depth,
        ),
        (
            x_min,
            x_max,
            half_width - long_side_rail_thickness - mid_height_brace_depth,
            half_width - long_side_rail_thickness,
        ),
    ]
    add_rectangular_prisms(
        component,
        rectangles,
        z_start,
        mid_height_brace_height,
        adsk.fusion.FeatureOperations.JoinFeatureOperation,
        "MID_HEIGHT_LONG_SIDE_BRACES",
    )


def add_top_guide_plate(component, labware):
    """Create the full upper guide plate."""
    half_length = labware["rack_length"] / 2.0
    half_width = labware["rack_width"] / 2.0
    add_rectangular_prisms(
        component,
        [(-half_length, half_length, -half_width, half_width)],
        top_plate_bottom_z,
        top_plate_thickness,
        adsk.fusion.FeatureOperations.JoinFeatureOperation,
        "TOP_GUIDE_PLATE",
    )


def cut_guide_holes(component, labware, warning_log):
    """Cut all 48 through-guide holes through the top guide plate."""
    top_plane = create_offset_plane(component, rack_height, "TOP_GUIDE_HOLE_PLANE")
    return cut_circular_profiles(
        component,
        top_plane,
        labware["positions"],
        guide_hole_diameter,
        -(top_plate_thickness + 0.2),
        "BATCHED_TOP_GUIDE_HOLE_CUT",
        warning_log,
    )


def cut_lower_seats(component, labware, warning_log):
    """Cut all 48 shallow lower tube seats in the bottom deck."""
    bottom_deck_top_plane = create_offset_plane(
        component,
        bottom_deck_thickness,
        "LOWER_SEAT_PLANE",
    )
    return cut_circular_profiles(
        component,
        bottom_deck_top_plane,
        labware["positions"],
        lower_seat_diameter,
        -lower_seat_depth,
        "BATCHED_LOWER_SEAT_CUT",
        warning_log,
    )


def add_tube_placeholders(component, labware):
    """Optionally add separate 5 mm cylinders for visual clearance checking."""
    if not show_tube_placeholders:
        return False

    plane = create_offset_plane(component, tube_tip_z(), "TUBE_PLACEHOLDER_PLANE")
    sketch = component.sketches.add(plane)
    sketch.name = "TUBE_PLACEHOLDERS_SKETCH"
    add_circles(sketch, labware["positions"], nmr_tube_diameter)

    extrudes = component.features.extrudeFeatures
    extrude_input = extrudes.createInput(
        profile_collection(sketch),
        adsk.fusion.FeatureOperations.NewBodyFeatureOperation,
    )
    extrude_input.setDistanceExtent(False, value_mm(nmr_tube_length))
    feature = extrudes.add(extrude_input)
    feature.name = "NMR_TUBE_PLACEHOLDERS"

    for index in range(feature.bodies.count):
        feature.bodies.item(index).name = f"NMR_TUBE_PLACEHOLDER_{index + 1:02d}"

    return True


def build_model(root_component, labware, warning_log):
    """Build the complete NMR rack in Fusion."""
    component = create_component(root_component, component_name)

    add_bottom_deck(component, labware)
    add_vertical_supports(component, labware)
    add_mid_height_long_braces(component, labware)
    add_top_guide_plate(component, labware)

    guide_batch_used = cut_guide_holes(component, labware, warning_log)
    lower_seat_batch_used = cut_lower_seats(component, labware, warning_log)
    column_labels_added = add_column_label_features(component, None, labware)
    row_labels_added = add_row_label_features(component, None, labware)
    owner_label_added = add_owner_label_feature(component, None, labware)
    labels_added = column_labels_added and row_labels_added and owner_label_added
    placeholders_added = add_tube_placeholders(component, labware)

    return component, guide_batch_used, lower_seat_batch_used, labels_added, placeholders_added


# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------

def format_position_summary(labware):
    positions_by_name = {item["name"]: item for item in labware["positions"]}
    lines = []
    for name in ("A1", "A8", "F1", "F8"):
        item = positions_by_name.get(name)
        if item:
            lines.append(
                f"{name}: JSON ({item['json_x']:.2f}, {item['json_y']:.2f}) "
                f"-> centered ({item['x']:.2f}, {item['y']:.2f})"
            )
    return "\n".join(lines)


def model_summary(
    labware,
    warning_log,
    guide_batch_used,
    lower_seat_batch_used,
    labels_added,
    placeholders_added,
):
    """Return a concise Fusion message-box summary."""
    positions = labware["positions"]
    pitch = minimum_pitch(positions)
    total_clearance = guide_hole_diameter - nmr_tube_diameter
    radial_clearance = total_clearance / 2.0

    summary = (
        f"Version: {version}\n\n"
        f"Embedded labware source: {labware['source']}\n"
        f"Rack footprint: {labware['rack_length']:.2f} x {labware['rack_width']:.2f} mm\n"
        f"Layout: {len(labware['rows'])} rows x {len(labware['cols'])} columns, "
        f"{len(positions)} wells\n"
        f"Minimum JSON pitch: {pitch:.2f} mm\n\n"
        f"NMR tube diameter/length: {nmr_tube_diameter:.2f} / {nmr_tube_length:.2f} mm\n"
        f"Guide-hole diameter: {guide_hole_diameter:.2f} mm\n"
        f"Guide-hole total/radial clearance: {total_clearance:.2f} / "
        f"{radial_clearance:.2f} mm\n"
        f"Lower-seat diameter/depth: {lower_seat_diameter:.2f} / "
        f"{lower_seat_depth:.2f} mm\n"
        f"Guide-hole wall thickness: {guide_hole_wall_thickness(positions):.2f} mm\n"
        f"Lower-seat wall thickness: {lower_seat_wall_thickness(positions):.2f} mm\n\n"
        f"Bottom deck thickness: {bottom_deck_thickness:.2f} mm\n"
        f"Top guide plate: Z {top_plate_bottom_z:.2f} to {rack_height:.2f} mm\n"
        f"Rack height: {rack_height:.2f} mm\n"
        f"Support span: {support_span():.2f} mm\n"
        f"Tube exposed above top plate: {tube_exposed_height():.2f} mm\n"
        f"Mid-height braces: {add_mid_height_braces}\n\n"
        f"Guide holes batched: {guide_batch_used}\n"
        f"Lower seats batched: {lower_seat_batch_used}\n"
        f"Upper side labels added: {labels_added}\n"
        f"Column labels: 1-8 on upper long side at Z {upper_side_label_z:.2f} mm\n"
        f"Row labels: A-F on upper short side at Z {upper_side_label_z:.2f} mm\n"
        f"Owner label: {owner_label_text} on opposite upper long side\n"
        f"Text size/depth: {index_label_size:.2f} / {side_label_depth:.2f} mm\n"
        f"Tube placeholders generated: {placeholders_added}\n"
        f"Component/body: {component_name} / {body_name}\n\n"
        f"Position checks:\n{format_position_summary(labware)}"
    )

    if warning_log:
        summary += "\n\nWarnings:\n- " + "\n- ".join(warning_log)

    return summary


# ---------------------------------------------------------------------------
# Fusion entry points
# ---------------------------------------------------------------------------

def run(context):
    """Fusion calls this when the script is run from the Scripts dialog."""
    ui = None
    warning_log = []

    try:
        labware = load_labware_definition()
        validate_parameters(labware)

        app = adsk.core.Application.get()
        ui = app.userInterface

        app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        design = adsk.fusion.Design.cast(app.activeProduct)

        try:
            design.unitsManager.defaultLengthUnits = "mm"
        except Exception:
            pass

        (
            _,
            guide_batch_used,
            lower_seat_batch_used,
            labels_added,
            placeholders_added,
        ) = build_model(design.rootComponent, labware, warning_log)

        ui.messageBox(
            model_summary(
                labware,
                warning_log,
                guide_batch_used,
                lower_seat_batch_used,
                labels_added,
                placeholders_added,
            )
        )

    except Exception:
        if ui:
            ui.messageBox("Script failed:\n\n{}".format(traceback.format_exc()))
        raise


def stop(context):
    """Fusion calls this when the script is stopped from the Scripts dialog."""
    pass
