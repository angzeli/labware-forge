"""Fusion 360 script for an 8-well vial holder plate front-label test.

How to run in Autodesk Fusion 360:
1. Open Fusion 360.
2. Go to Utilities > Add-ins > Scripts and Add-ins.
3. Select the Scripts tab.
4. Click the green plus/add button and choose the folder containing this file.
5. Select this script and click Run.

This creates one editable Fusion solid:
- The working v2.1 plate geometry.
- Front-side column labels 4, 3, 2, 1 engraved into the front wall.
- Row labels A and B engraved into the right side wall.
- Plate ID ETS-01 engraved into the opposite long side wall.

No top-face labels, side slots, grooves, or extra geometry are added.
"""

import traceback

import adsk.core
import adsk.fusion


# ---------------------------------------------------------------------------
# Parameters
# ---------------------------------------------------------------------------

version = "v2.4-optional-short-side-label"

# Base plate dimensions, in millimetres.
plate_length = 125.0
plate_width = 85.0
plate_height = 15.0

# Conservative external edge treatment for the rectangular plate.
outer_edge_fillet = 2.0
outer_edge_chamfer = 0.5

# Vial and blind well dimensions, in millimetres.
vial_outer_diameter = 27.5
hole_diameter = 29.0
hole_depth = 13.0

# The vial outer diameter is 27.5 mm. A 29.0 mm main well gives 1.5 mm
# total clearance, or 0.75 mm radial clearance, which should be comfortable
# for FDM printing. With a 15.0 mm plate and 13.0 mm well depth, the remaining
# bottom thickness is 2.0 mm.

# Shallow top rim/counterbore dimensions, in millimetres.
top_rim_diameter = 30.8
top_rim_depth = 1.0
well_entry_chamfer = 0.2

# Uniform 2 x 4 well grid, in millimetres from the plate centre.
x_spacing = 29.5
y_spacing = 41.2

x_positions = [
    -1.5 * x_spacing,
    -0.5 * x_spacing,
    0.5 * x_spacing,
    1.5 * x_spacing,
]

y_positions = [
    -0.5 * y_spacing,
    0.5 * y_spacing,
]

hole_positions = [(x, y) for y in y_positions for x in x_positions]

# Front-label test parameters.
add_front_column_labels = True
add_row_labels = True
add_plate_id_label = True

column_labels = ["1", "2", "3", "4"]
front_side_display_labels = ["4", "3", "2", "1"]
row_labels = ["B", "A"]
plate_id_text = "Angze"
opposite_short_side_text = "ETS-01"

side_label_font = "Arial"
side_label_size = 5.0
# A slightly deeper side engraving gives the letters a visible recessed face
# instead of looking like flat outline curves in Fusion's shaded view.
side_label_depth = 0.6
side_label_z = 0.0
front_text_rotation_deg = 180
right_side_text_rotation_deg = 180
back_side_text_rotation_deg = 180
opposite_short_side_text_rotation_deg = 180
front_text_x_offset = 0.0
right_text_y_offset = 0.0
back_text_x_offset = 0.0
opposite_short_text_y_offset = 0.0
# The current Fusion body is extruded from Z=0 to Z=plate_height, so this places
# side_label_z=0.0 at the actual visual centre of the side wall.
front_text_z_offset = plate_height / 2.0
right_text_z_offset = front_text_z_offset
back_text_z_offset = front_text_z_offset
opposite_short_text_z_offset = front_text_z_offset

front_text_cut_direction = -1
right_text_cut_direction = -1
back_text_cut_direction = -1
opposite_short_text_cut_direction = -1

label_mode = "engraved"
strict_text = True
hide_label_sketches_after_cut = True

# Orientation controls for the front XZ sketch. For the direct side-face sketch,
# 180 degrees is represented by flipping both Fusion text axes.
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

# Reserved export names if direct export is added later.
stl_filename = "vial_plate_v2_3_side_labels.stl"
step_filename = "vial_plate_v2_3_side_labels.step"

# Fusion object names.
component_name = "VIAL_PLATE_V2_3_SIDE_LABELS"
body_name = "vial_plate_v2_3_side_labels_body"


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
# Derived dimensions
# ---------------------------------------------------------------------------

def total_vial_clearance():
    """Return the total vial-to-hole diameter clearance in millimetres."""
    return hole_diameter - vial_outer_diameter


def radial_clearance():
    """Return the radial vial-to-hole clearance in millimetres."""
    return total_vial_clearance() / 2.0


def bottom_thickness():
    """Return the remaining material below the blind wells."""
    return plate_height - hole_depth


def main_horizontal_wall_thickness():
    """Return the wall thickness between neighbouring main wells in each row."""
    return x_spacing - hole_diameter


def main_vertical_wall_thickness():
    """Return the wall thickness between neighbouring main wells in each column."""
    return y_spacing - hole_diameter


def visual_horizontal_rim_thickness():
    """Return the visual rim-to-rim thickness between neighbouring top rims."""
    return x_spacing - top_rim_diameter


def visual_vertical_rim_thickness():
    """Return the visual rim-to-rim thickness between top rim rows."""
    return y_spacing - top_rim_diameter


def minimum_top_rim_edge_margin():
    """Return the closest rim-to-outer-edge margin in XY."""
    half_length = plate_length / 2.0
    half_width = plate_width / 2.0
    rim_radius = top_rim_diameter / 2.0

    margins = []
    for x, y in hole_positions:
        margins.append(half_length - (abs(x) + rim_radius))
        margins.append(half_width - (abs(y) + rim_radius))

    return min(margins)


def front_label_positions():
    """Return column label text and X positions."""
    return list(
        zip(
            front_side_display_labels,
            [x + front_text_x_offset for x in sorted(x_positions)],
        )
    )


def row_label_positions():
    """Return row label text and Y positions on the right side."""
    lower_y, upper_y = sorted(y_positions)
    return [
        (row_labels[0], upper_y + right_text_y_offset),
        (row_labels[1], lower_y + right_text_y_offset),
    ]


def plate_id_position():
    """Return the centred plate ID position on the opposite long side."""
    return back_text_x_offset


def opposite_short_side_position():
    """Return the centred label position on the unlabeled short side."""
    return opposite_short_text_y_offset


def front_label_effective_z():
    """Return the actual Fusion Z coordinate used for front-side labels."""
    return side_label_z + front_text_z_offset


def right_label_effective_z():
    """Return the actual Fusion Z coordinate used for right-side labels."""
    return side_label_z + right_text_z_offset


def back_label_effective_z():
    """Return the actual Fusion Z coordinate used for back-side labels."""
    return side_label_z + back_text_z_offset


def opposite_short_label_effective_z():
    """Return the actual Fusion Z coordinate used for optional short-side text."""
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
    if plate_length <= 0:
        raise ValueError(f"plate_length ({plate_length} mm) must be positive.")

    if plate_width <= 0:
        raise ValueError(f"plate_width ({plate_width} mm) must be positive.")

    if plate_height <= 0:
        raise ValueError(f"plate_height ({plate_height} mm) must be positive.")

    if hole_diameter <= 0:
        raise ValueError(f"hole_diameter ({hole_diameter} mm) must be positive.")

    if hole_depth <= 0:
        raise ValueError(f"hole_depth ({hole_depth} mm) must be positive.")

    if hole_depth >= plate_height:
        raise ValueError(
            f"hole_depth ({hole_depth} mm) must be less than "
            f"plate_height ({plate_height} mm)."
        )

    if vial_outer_diameter <= 0:
        raise ValueError(
            f"vial_outer_diameter ({vial_outer_diameter} mm) must be positive."
        )

    if top_rim_diameter <= hole_diameter:
        raise ValueError(
            f"top_rim_diameter ({top_rim_diameter} mm) must be larger than "
            f"hole_diameter ({hole_diameter} mm)."
        )

    if top_rim_depth <= 0:
        raise ValueError(f"top_rim_depth ({top_rim_depth} mm) must be positive.")

    if top_rim_depth >= hole_depth:
        raise ValueError(
            f"top_rim_depth ({top_rim_depth} mm) must be less than "
            f"hole_depth ({hole_depth} mm)."
        )

    if outer_edge_fillet < 0:
        raise ValueError(
            f"outer_edge_fillet ({outer_edge_fillet} mm) cannot be negative."
        )

    if outer_edge_chamfer < 0:
        raise ValueError(
            f"outer_edge_chamfer ({outer_edge_chamfer} mm) cannot be negative."
        )

    if well_entry_chamfer < 0:
        raise ValueError(
            f"well_entry_chamfer ({well_entry_chamfer} mm) cannot be negative."
        )

    if outer_edge_fillet >= minimum_top_rim_edge_margin():
        raise ValueError(
            f"outer_edge_fillet ({outer_edge_fillet} mm) is too large for the "
            f"nearest top rim margin ({minimum_top_rim_edge_margin():.2f} mm)."
        )

    if label_mode != "engraved":
        raise ValueError("label_mode must be 'engraved' for this test script.")

    if side_label_depth <= 0:
        raise ValueError(f"side_label_depth ({side_label_depth} mm) must be positive.")

    if side_label_depth >= 1.0:
        raise ValueError(f"side_label_depth ({side_label_depth} mm) must be below 1.0 mm.")

    if side_label_size <= 0:
        raise ValueError(f"side_label_size ({side_label_size} mm) must be positive.")

    if abs(side_label_z) >= plate_height / 2.0:
        raise ValueError(
            f"side_label_z ({side_label_z} mm) must lie inside the side-wall height."
        )

    if len(column_labels) != 4:
        raise ValueError("column_labels must contain exactly four labels.")

    if len(front_side_display_labels) != 4:
        raise ValueError("front_side_display_labels must contain exactly four labels.")

    if len(row_labels) != 2:
        raise ValueError("row_labels must contain exactly two labels.")

    if add_plate_id_label and not plate_id_text:
        raise ValueError("plate_id_text must not be empty when add_plate_id_label is True.")

    half_length = plate_length / 2.0
    effective_z = front_label_effective_z()
    for text, x in front_label_positions():
        text_width, text_height = approximate_text_size(text, side_label_size)
        x_margin = half_length - (abs(x) + text_width / 2.0)
        z_margin = min(effective_z, plate_height - effective_z) - text_height / 2.0
        if x_margin < 2.0:
            raise ValueError(
                f"Column label '{text}' at x={x} mm is too close to an outside corner."
            )
        if z_margin < 2.0:
            raise ValueError(
                f"Column label '{text}' at z={effective_z} mm is too close to "
                "the top or bottom edge."
            )

    right_effective_z = right_label_effective_z()
    for text, y in row_label_positions():
        text_width, text_height = approximate_text_size(text, side_label_size)
        y_margin = plate_width / 2.0 - (abs(y) + text_width / 2.0)
        z_margin = min(right_effective_z, plate_height - right_effective_z) - text_height / 2.0
        if y_margin < 2.0:
            raise ValueError(
                f"Row label '{text}' at y={y} mm is too close to an outside corner."
            )
        if z_margin < 2.0:
            raise ValueError(
                f"Row label '{text}' at z={right_effective_z} mm is too close to "
                "the top or bottom edge."
            )

    if add_plate_id_label:
        text_width, text_height = approximate_text_size(plate_id_text, side_label_size)
        back_x = plate_id_position()
        back_effective_z = back_label_effective_z()
        x_margin = half_length - (abs(back_x) + text_width / 2.0)
        z_margin = min(back_effective_z, plate_height - back_effective_z) - text_height / 2.0
        if x_margin < 2.0:
            raise ValueError(
                f"Plate ID '{plate_id_text}' at x={back_x} mm is too close to an outside corner."
            )
        if z_margin < 2.0:
            raise ValueError(
                f"Plate ID '{plate_id_text}' at z={back_effective_z} mm is too close to "
                "the top or bottom edge."
            )

    if opposite_short_side_text:
        text_width, text_height = approximate_text_size(
            opposite_short_side_text, side_label_size
        )
        side_y = opposite_short_side_position()
        side_z = opposite_short_label_effective_z()
        y_margin = plate_width / 2.0 - (abs(side_y) + text_width / 2.0)
        z_margin = min(side_z, plate_height - side_z) - text_height / 2.0
        if y_margin < 2.0:
            raise ValueError(
                f"Opposite short-side text '{opposite_short_side_text}' at y={side_y} mm "
                "is too close to an outside corner."
            )
        if z_margin < 2.0:
            raise ValueError(
                f"Opposite short-side text '{opposite_short_side_text}' at z={side_z} mm "
                "is too close to the top or bottom edge."
            )


def print_relevant_warnings():
    """Return non-fatal printability warnings."""
    warnings_out = []

    if bottom_thickness() < 2.0:
        warnings_out.append(
            "Bottom thickness is below 2.0 mm; this may be thin for FDM printing."
        )

    if main_horizontal_wall_thickness() < 1.0:
        warnings_out.append(
            "Main horizontal wall thickness is below 1.0 mm; "
            "this may be fragile for FDM printing."
        )

    if visual_horizontal_rim_thickness() < 0.0:
        warnings_out.append(
            "Visual horizontal rim-to-rim thickness is below 0.0 mm; "
            "top rims overlap visually."
        )

    if total_vial_clearance() < 1.0:
        warnings_out.append("Total vial clearance is below 1.0 mm; vial fit may be tight.")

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


def profile_loop_count(profile):
    """Return the number of loops in a sketch profile."""
    try:
        return profile.profileLoops.count
    except Exception:
        return 1


def profile_bbox_metrics(profile):
    """Return bounding-box metrics in millimetres for a sketch profile."""
    box = profile.boundingBox
    min_x = box.minPoint.x * 10.0
    max_x = box.maxPoint.x * 10.0
    min_y = box.minPoint.y * 10.0
    max_y = box.maxPoint.y * 10.0
    return {
        "min_x": min_x,
        "max_x": max_x,
        "min_y": min_y,
        "max_y": max_y,
        "width": max_x - min_x,
        "height": max_y - min_y,
    }


def profile_contains_profile(outer, inner, tolerance_mm=0.03):
    """Return True when one profile bounding box contains another."""
    return (
        outer["min_x"] <= inner["min_x"] + tolerance_mm
        and outer["max_x"] >= inner["max_x"] - tolerance_mm
        and outer["min_y"] <= inner["min_y"] + tolerance_mm
        and outer["max_y"] >= inner["max_y"] - tolerance_mm
    )


def collect_profiles(sketch, reject_box_width_mm=None, reject_box_height_mm=None):
    """Collect filled glyph profiles, excluding text boxes and nested counters."""
    candidates = []
    for index in range(sketch.profiles.count):
        profile = sketch.profiles.item(index)
        metrics = profile_bbox_metrics(profile)

        if metrics["width"] <= 0.03 or metrics["height"] <= 0.03:
            continue

        if reject_box_width_mm and reject_box_height_mm:
            looks_like_text_boundary = (
                metrics["width"] > reject_box_width_mm * 0.85
                and metrics["height"] > reject_box_height_mm * 0.85
            )
            if looks_like_text_boundary:
                continue

        candidates.append(
            {
                "profile": profile,
                "metrics": metrics,
                "loop_count": profile_loop_count(profile),
                "area_hint": metrics["width"] * metrics["height"],
            }
        )

    profiles = adsk.core.ObjectCollection.create()
    for index, candidate in enumerate(candidates):
        is_counter_profile = False
        for other_index, other in enumerate(candidates):
            if index == other_index:
                continue

            if other["area_hint"] <= candidate["area_hint"]:
                continue

            if profile_contains_profile(other["metrics"], candidate["metrics"]):
                is_counter_profile = True
                break

        if not is_counter_profile:
            profiles.add(candidate["profile"])

    return profiles


def front_side_face(body):
    """Return the largest planar face on the front side of the plate body."""
    if body is None:
        raise ValueError("Cannot find front label face because target body is None.")

    target_y = -plate_width / 2.0
    best_face = None
    best_area = 0.0

    for face in body.faces:
        box = face.boundingBox
        on_front_plane = (
            close_cm(box.minPoint.y, mm(target_y), 0.15)
            and close_cm(box.maxPoint.y, mm(target_y), 0.15)
        )
        if not on_front_plane:
            continue

        x_span = (box.maxPoint.x - box.minPoint.x) * 10.0
        z_span = (box.maxPoint.z - box.minPoint.z) * 10.0
        if x_span < plate_length * 0.5 or z_span < plate_height * 0.4:
            continue

        if face.area > best_area:
            best_face = face
            best_area = face.area

    if best_face is None:
        raise RuntimeError("Could not find a planar front side face for label engraving.")

    return best_face


def back_side_face(body):
    """Return the largest planar face on the back side of the plate body."""
    if body is None:
        raise ValueError("Cannot find back label face because target body is None.")

    target_y = plate_width / 2.0
    best_face = None
    best_area = 0.0

    for face in body.faces:
        box = face.boundingBox
        on_back_plane = (
            close_cm(box.minPoint.y, mm(target_y), 0.15)
            and close_cm(box.maxPoint.y, mm(target_y), 0.15)
        )
        if not on_back_plane:
            continue

        x_span = (box.maxPoint.x - box.minPoint.x) * 10.0
        z_span = (box.maxPoint.z - box.minPoint.z) * 10.0
        if x_span < plate_length * 0.5 or z_span < plate_height * 0.4:
            continue

        if face.area > best_area:
            best_face = face
            best_area = face.area

    if best_face is None:
        raise RuntimeError("Could not find a planar back side face for label engraving.")

    return best_face


def right_side_face(body):
    """Return the largest planar face on the right side of the plate body."""
    if body is None:
        raise ValueError("Cannot find right label face because target body is None.")

    target_x = plate_length / 2.0
    best_face = None
    best_area = 0.0

    for face in body.faces:
        box = face.boundingBox
        on_right_plane = (
            close_cm(box.minPoint.x, mm(target_x), 0.15)
            and close_cm(box.maxPoint.x, mm(target_x), 0.15)
        )
        if not on_right_plane:
            continue

        y_span = (box.maxPoint.y - box.minPoint.y) * 10.0
        z_span = (box.maxPoint.z - box.minPoint.z) * 10.0
        if y_span < plate_width * 0.5 or z_span < plate_height * 0.4:
            continue

        if face.area > best_area:
            best_face = face
            best_area = face.area

    if best_face is None:
        raise RuntimeError("Could not find a planar right side face for label engraving.")

    return best_face


def left_side_face(body):
    """Return the largest planar face on the left side of the plate body."""
    if body is None:
        raise ValueError("Cannot find left label face because target body is None.")

    target_x = -plate_length / 2.0
    best_face = None
    best_area = 0.0

    for face in body.faces:
        box = face.boundingBox
        on_left_plane = (
            close_cm(box.minPoint.x, mm(target_x), 0.15)
            and close_cm(box.maxPoint.x, mm(target_x), 0.15)
        )
        if not on_left_plane:
            continue

        y_span = (box.maxPoint.y - box.minPoint.y) * 10.0
        z_span = (box.maxPoint.z - box.minPoint.z) * 10.0
        if y_span < plate_width * 0.5 or z_span < plate_height * 0.4:
            continue

        if face.area > best_area:
            best_face = face
            best_area = face.area

    if best_face is None:
        raise RuntimeError("Could not find a planar left side face for label engraving.")

    return best_face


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
    """Return True for the original four external vertical corner edges."""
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
    """Return True for an external top or bottom perimeter edge."""
    box = edge.boundingBox
    half_length = plate_length / 2.0
    half_width = plate_width / 2.0

    on_requested_plane = (
        close_cm(box.minPoint.z, mm(z_mm), tolerance_mm)
        and close_cm(box.maxPoint.z, mm(z_mm), tolerance_mm)
    )
    touches_outer_xy = (
        close_cm(box.minPoint.x, mm(-half_length), tolerance_mm)
        or close_cm(box.maxPoint.x, mm(half_length), tolerance_mm)
        or close_cm(box.minPoint.y, mm(-half_width), tolerance_mm)
        or close_cm(box.maxPoint.y, mm(half_width), tolerance_mm)
    )

    return on_requested_plane and touches_outer_xy


def add_constant_fillet(component, edge_collection, radius_mm, warning_log, label):
    """Apply a constant-radius fillet, logging instead of failing if fragile."""
    if radius_mm <= 0 or edge_collection.count < 1:
        return None

    try:
        fillets = component.features.filletFeatures
        fillet_input = fillets.createInput()
        fillet_input.addConstantRadiusEdgeSet(edge_collection, value_mm(radius_mm), True)
        return fillets.add(fillet_input)
    except Exception as exc:
        warning_log.append(f"{label} fillet skipped for stability ({exc}).")
        return None


def add_equal_distance_chamfer(component, edge_collection, distance_mm, warning_log, label):
    """Apply an equal-distance chamfer, logging instead of failing if fragile."""
    if distance_mm <= 0 or edge_collection.count < 1:
        return None

    try:
        chamfers = component.features.chamferFeatures
        chamfer_input = chamfers.createInput(edge_collection, True)
        chamfer_input.setToEqualDistance(value_mm(distance_mm))
        return chamfers.add(chamfer_input)
    except Exception as exc:
        warning_log.append(f"{label} chamfer skipped for stability ({exc}).")
        return None


def collect_edges(body, predicate):
    """Collect body edges matching a predicate into a Fusion ObjectCollection."""
    edges = adsk.core.ObjectCollection.create()
    for edge in body.edges:
        if predicate(edge):
            edges.add(edge)
    return edges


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
    """Cut the full-depth 29.0 mm functional blind wells."""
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
    """Cut shallow 30.8 mm top rims/counterbores at each well entrance."""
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
    """Return a circular or arc edge radius in millimetres, or None."""
    geometry = edge.geometry

    circle_type = getattr(adsk.core, "Circle3D", None)
    if circle_type:
        circle = circle_type.cast(geometry)
        if circle:
            return circle.radius * 10.0

    arc_type = getattr(adsk.core, "Arc3D", None)
    if arc_type:
        arc = arc_type.cast(geometry)
        if arc:
            return arc.radius * 10.0

    radius = getattr(geometry, "radius", None)
    if radius is not None:
        return radius * 10.0

    return None


def apply_well_entry_chamfer(component, warning_log):
    """Apply a tiny chamfer to the top entrance arcs of the counterbores."""
    if well_entry_chamfer <= 0:
        return

    if component.bRepBodies.count < 1:
        warning_log.append("Well entry chamfer skipped; no body found.")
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
            "The v2.1 counterbore still provides the cleaner entrance."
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
# Front-label text helpers
# ---------------------------------------------------------------------------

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


def front_text_face(body):
    """Return the actual front BRep face used for side-wall label sketches."""
    return front_side_face(body)


def right_text_face(body):
    """Return the actual right BRep face used for row-label sketches."""
    return right_side_face(body)


def opposite_short_text_face(body):
    """Return the actual left BRep face used for optional short-side text."""
    return left_side_face(body)


def back_text_face(body):
    """Return the actual back BRep face used for plate-ID sketches."""
    return back_side_face(body)


def front_text_box_points(sketch, x_mm, z_mm, text, size_mm):
    """Return sketch-local text-box points converted from model X/Z positions."""
    text_width, text_height = approximate_text_size(text, size_mm)
    box_width = text_width + 3.0
    box_height = text_height + 2.0

    # Convert model-space points on the actual side face into sketch-local
    # coordinates. This avoids guessing the local axes of Fusion's face sketch.
    y_mm = -plate_width / 2.0
    corner_a = sketch.modelToSketchSpace(
        make_point(x_mm - box_width / 2.0, y_mm, z_mm - box_height / 2.0)
    )
    corner_b = sketch.modelToSketchSpace(
        make_point(x_mm + box_width / 2.0, y_mm, z_mm + box_height / 2.0)
    )
    return corner_a, corner_b, box_width, box_height


def right_text_box_points(sketch, y_mm, z_mm, text, size_mm):
    """Return sketch-local text-box points for the right-side Y/Z text layout."""
    text_width, text_height = approximate_text_size(text, size_mm)
    box_width = text_width + 3.0
    box_height = text_height + 2.0

    x_mm = plate_length / 2.0
    corner_a = sketch.modelToSketchSpace(
        make_point(x_mm, y_mm - box_width / 2.0, z_mm - box_height / 2.0)
    )
    corner_b = sketch.modelToSketchSpace(
        make_point(x_mm, y_mm + box_width / 2.0, z_mm + box_height / 2.0)
    )
    return corner_a, corner_b, box_width, box_height


def opposite_short_text_box_points(sketch, y_mm, z_mm, text, size_mm):
    """Return sketch-local text-box points for the left-side Y/Z text layout."""
    text_width, text_height = approximate_text_size(text, size_mm)
    box_width = text_width + 3.0
    box_height = text_height + 2.0

    x_mm = -plate_length / 2.0
    corner_a = sketch.modelToSketchSpace(
        make_point(x_mm, y_mm - box_width / 2.0, z_mm - box_height / 2.0)
    )
    corner_b = sketch.modelToSketchSpace(
        make_point(x_mm, y_mm + box_width / 2.0, z_mm + box_height / 2.0)
    )
    return corner_a, corner_b, box_width, box_height


def back_text_box_points(sketch, x_mm, z_mm, text, size_mm):
    """Return sketch-local text-box points for the opposite long-side X/Z layout."""
    text_width, text_height = approximate_text_size(text, size_mm)
    box_width = text_width + 3.0
    box_height = text_height + 2.0

    y_mm = plate_width / 2.0
    corner_a = sketch.modelToSketchSpace(
        make_point(x_mm - box_width / 2.0, y_mm, z_mm - box_height / 2.0)
    )
    corner_b = sketch.modelToSketchSpace(
        make_point(x_mm + box_width / 2.0, y_mm, z_mm + box_height / 2.0)
    )
    return corner_a, corner_b, box_width, box_height


def add_front_side_engraved_text(root_comp, body, text, x, z, size, depth):
    """Engrave one front-side text label into the vertical front wall."""
    sketch = root_comp.sketches.add(front_text_face(body))
    sketch.name = f"FRONT_LABEL_{text}_SKETCH"

    text_input = create_sketch_text_input(sketch.sketchTexts, text, size)
    text_input.fontName = side_label_font
    text_input.isHorizontalFlip = front_text_flip_horizontal
    text_input.isVerticalFlip = front_text_flip_vertical

    corner_a, corner_b, box_width, box_height = front_text_box_points(
        sketch, x, z, text, size
    )
    text_input.setAsMultiLine(
        corner_a,
        corner_b,
        adsk.core.HorizontalAlignments.CenterHorizontalAlignment,
        adsk.core.VerticalAlignments.MiddleVerticalAlignment,
        0,
    )

    sketch_text = sketch.sketchTexts.add(text_input)
    if sketch_text is None:
        raise RuntimeError(f"Front label '{text}' could not create SketchText.")

    # Cut the native SketchText object directly so Fusion preserves filled glyph
    # regions and internal counters such as A, B, 4, and 0.
    extrudes = root_comp.features.extrudeFeatures
    cut_input = extrudes.createInput(
        sketch_text,
        adsk.fusion.FeatureOperations.CutFeatureOperation,
    )
    if body is None:
        raise ValueError("Cannot engrave front label because target body is None.")

    cut_input.setDistanceExtent(False, value_mm(depth * front_text_cut_direction))
    feature = extrudes.add(cut_input)
    feature.name = f"FRONT_LABEL_{text}_CUT"
    hide_label_sketch(sketch)
    return feature


def add_right_side_engraved_text(root_comp, body, text, y, z, size, depth):
    """Engrave one row label into the right vertical wall."""
    sketch = root_comp.sketches.add(right_text_face(body))
    sketch.name = f"RIGHT_ROW_LABEL_{text}_SKETCH"

    text_input = create_sketch_text_input(sketch.sketchTexts, text, size)
    text_input.fontName = side_label_font
    text_input.isHorizontalFlip = right_text_flip_horizontal
    text_input.isVerticalFlip = right_text_flip_vertical

    corner_a, corner_b, box_width, box_height = right_text_box_points(
        sketch, y, z, text, size
    )
    text_input.setAsMultiLine(
        corner_a,
        corner_b,
        adsk.core.HorizontalAlignments.CenterHorizontalAlignment,
        adsk.core.VerticalAlignments.MiddleVerticalAlignment,
        0,
    )

    sketch_text = sketch.sketchTexts.add(text_input)
    if sketch_text is None:
        raise RuntimeError(f"Right row label '{text}' could not create SketchText.")

    extrudes = root_comp.features.extrudeFeatures
    cut_input = extrudes.createInput(
        sketch_text,
        adsk.fusion.FeatureOperations.CutFeatureOperation,
    )
    if body is None:
        raise ValueError("Cannot engrave right row label because target body is None.")

    cut_input.setDistanceExtent(False, value_mm(depth * right_text_cut_direction))
    feature = extrudes.add(cut_input)
    feature.name = f"RIGHT_ROW_LABEL_{text}_CUT"
    hide_label_sketch(sketch)
    return feature


def add_opposite_short_side_engraved_text(root_comp, body, text, y, z, size, depth):
    """Engrave optional text into the left short vertical wall."""
    sketch = root_comp.sketches.add(opposite_short_text_face(body))
    sketch.name = "OPPOSITE_SHORT_SIDE_LABEL_SKETCH"

    text_input = create_sketch_text_input(sketch.sketchTexts, text, size)
    text_input.fontName = side_label_font
    text_input.isHorizontalFlip = opposite_short_text_flip_horizontal
    text_input.isVerticalFlip = opposite_short_text_flip_vertical

    corner_a, corner_b, box_width, box_height = opposite_short_text_box_points(
        sketch, y, z, text, size
    )
    text_input.setAsMultiLine(
        corner_a,
        corner_b,
        adsk.core.HorizontalAlignments.CenterHorizontalAlignment,
        adsk.core.VerticalAlignments.MiddleVerticalAlignment,
        0,
    )

    sketch_text = sketch.sketchTexts.add(text_input)
    if sketch_text is None:
        raise RuntimeError(
            f"Opposite short-side text '{text}' could not create SketchText."
        )

    extrudes = root_comp.features.extrudeFeatures
    cut_input = extrudes.createInput(
        sketch_text,
        adsk.fusion.FeatureOperations.CutFeatureOperation,
    )
    if body is None:
        raise ValueError(
            "Cannot engrave opposite short-side text because target body is None."
        )

    cut_input.setDistanceExtent(
        False,
        value_mm(depth * opposite_short_text_cut_direction),
    )
    feature = extrudes.add(cut_input)
    feature.name = "OPPOSITE_SHORT_SIDE_LABEL_CUT"
    hide_label_sketch(sketch)
    return feature


def add_back_side_engraved_text(root_comp, body, text, x, z, size, depth):
    """Engrave the plate ID into the opposite long vertical wall."""
    sketch = root_comp.sketches.add(back_text_face(body))
    sketch.name = "BACK_PLATE_ID_SKETCH"

    text_input = create_sketch_text_input(sketch.sketchTexts, text, size)
    text_input.fontName = side_label_font
    text_input.isHorizontalFlip = back_text_flip_horizontal
    text_input.isVerticalFlip = back_text_flip_vertical

    corner_a, corner_b, box_width, box_height = back_text_box_points(
        sketch, x, z, text, size
    )
    text_input.setAsMultiLine(
        corner_a,
        corner_b,
        adsk.core.HorizontalAlignments.CenterHorizontalAlignment,
        adsk.core.VerticalAlignments.MiddleVerticalAlignment,
        0,
    )

    sketch_text = sketch.sketchTexts.add(text_input)
    if sketch_text is None:
        raise RuntimeError(f"Plate ID '{text}' could not create SketchText.")

    extrudes = root_comp.features.extrudeFeatures
    cut_input = extrudes.createInput(
        sketch_text,
        adsk.fusion.FeatureOperations.CutFeatureOperation,
    )
    if body is None:
        raise ValueError("Cannot engrave plate ID because target body is None.")

    cut_input.setDistanceExtent(False, value_mm(depth * back_text_cut_direction))
    feature = extrudes.add(cut_input)
    feature.name = "BACK_PLATE_ID_CUT"
    hide_label_sketch(sketch)
    return feature


def add_front_column_label_features(component, body):
    """Engrave only front-side labels in the physical display order."""
    if not add_front_column_labels:
        return False

    if component.bRepBodies.count > 0:
        body = component.bRepBodies.item(0)

    for text, x in front_label_positions():
        add_front_side_engraved_text(
            root_comp=component,
            body=body,
            text=text,
            x=x,
            z=front_label_effective_z(),
            size=side_label_size,
            depth=side_label_depth,
        )

    return True


def add_row_label_features(component, body):
    """Engrave right-side row labels A and B."""
    if not add_row_labels:
        return False

    if component.bRepBodies.count > 0:
        body = component.bRepBodies.item(0)

    for text, y in row_label_positions():
        add_right_side_engraved_text(
            root_comp=component,
            body=body,
            text=text,
            y=y,
            z=right_label_effective_z(),
            size=side_label_size,
            depth=side_label_depth,
        )
        if component.bRepBodies.count > 0:
            body = component.bRepBodies.item(0)

    return True


def add_plate_id_label_feature(component, body):
    """Engrave the plate ID on the long side opposite the front labels."""
    if not add_plate_id_label:
        return False

    if component.bRepBodies.count > 0:
        body = component.bRepBodies.item(0)

    add_back_side_engraved_text(
        root_comp=component,
        body=body,
        text=plate_id_text,
        x=plate_id_position(),
        z=back_label_effective_z(),
        size=side_label_size,
        depth=side_label_depth,
    )
    return True


def add_opposite_short_side_label_feature(component, body):
    """Optionally engrave text on the short side opposite the A/B labels."""
    if opposite_short_side_text == "":
        return True

    if component.bRepBodies.count > 0:
        body = component.bRepBodies.item(0)

    add_opposite_short_side_engraved_text(
        root_comp=component,
        body=body,
        text=opposite_short_side_text,
        y=opposite_short_side_position(),
        z=opposite_short_label_effective_z(),
        size=side_label_size,
        depth=side_label_depth,
    )
    return True


def build_model(root_component, warning_log):
    """Build the complete vial holder plate in Fusion."""
    component = create_component(root_component, component_name)

    # 1. Create the rectangular base plate.
    body = create_base_plate(component, warning_log)

    # 2. Apply conservative external edge treatment before internal cuts exist.
    apply_external_edge_treatment(component, body, warning_log)

    top_plane = create_xy_offset_plane(component, plate_height, "WELL_TOP_PLANE")

    # 3. Cut the full-depth main wells.
    cut_main_wells(component, top_plane)

    # 4. Cut the shallow top counterbores.
    cut_top_rims(component, top_plane)

    # 5. Optionally apply a tiny well-entry chamfer if Fusion selection is clean.
    apply_well_entry_chamfer(component, warning_log)

    # 6. Add side labels using the working front-label engraving pattern.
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


def format_hole_positions():
    """Return a readable representation of generated well centres."""
    return ", ".join(f"({x:.2f}, {y:.2f})" for x, y in hole_positions)


def format_front_label_positions():
    """Return a concise front-label-position summary."""
    return "\n".join(
        f"x = {x:.2f} mm -> {text}, z = {front_label_effective_z():.2f} mm"
        for text, x in front_label_positions()
    )


def format_row_label_positions():
    """Return a concise right-side row-label-position summary."""
    return "\n".join(
        f"y = {y:.2f} mm -> {text}, z = {right_label_effective_z():.2f} mm"
        for text, y in row_label_positions()
    )


def format_opposite_short_side_summary():
    """Return summary text for the optional unlabeled short-side label."""
    if opposite_short_side_text == "":
        return 'Opposite short-side text: none; side left flat'

    return (
        f'Opposite short-side text: "{opposite_short_side_text}" '
        "on left short side; engraved: True; "
        f"size = {side_label_size:.2f} mm; depth = {side_label_depth:.2f} mm"
    )


def model_summary(warning_log, labels_added):
    """Return a short summary for Fusion's message box."""
    warnings_out = print_relevant_warnings() + warning_log

    summary = (
        f"Version: {version}\n\n"
        f"Plate: {plate_length:.2f} x {plate_width:.2f} x {plate_height:.2f} mm\n"
        f"Number of wells: {len(hole_positions)}\n"
        f"Hole diameter: {hole_diameter:.2f} mm\n"
        f"Hole depth: {hole_depth:.2f} mm\n"
        f"Top rim diameter: {top_rim_diameter:.2f} mm\n"
        f"Top rim depth: {top_rim_depth:.2f} mm\n"
        f"Vial outer diameter: {vial_outer_diameter:.2f} mm\n"
        f"Total vial clearance: {total_vial_clearance():.2f} mm\n"
        f"Radial clearance: {radial_clearance():.2f} mm\n"
        f"Bottom thickness: {bottom_thickness():.2f} mm\n"
        f"X spacing: {x_spacing:.2f} mm\n"
        f"Y spacing: {y_spacing:.2f} mm\n"
        f"Main horizontal wall thickness: {main_horizontal_wall_thickness():.2f} mm\n"
        f"Main vertical wall thickness: {main_vertical_wall_thickness():.2f} mm\n"
        f"Visual horizontal rim-to-rim thickness: {visual_horizontal_rim_thickness():.2f} mm\n"
        f"Visual vertical rim-to-rim thickness: {visual_vertical_rim_thickness():.2f} mm\n"
        f"Outer edge fillet: {outer_edge_fillet:.2f} mm\n"
        f"Outer edge chamfer: {outer_edge_chamfer:.2f} mm\n"
        f"Hole positions: {format_hole_positions()}\n\n"
        f"All side labels added: {labels_added}\n"
        "Front long side: left to right = 4, 3, 2, 1\n"
        "Reason: this labelled side faces the back of the machine.\n"
        f"Front column label mapping:\n{format_front_label_positions()}\n"
        "Right short side: upper row = A, lower row = B\n"
        f"Right row label mapping:\n{format_row_label_positions()}\n"
        f"{format_opposite_short_side_summary()}\n"
        f"Opposite long side: centre = {plate_id_text}\n"
        f"Plate ID position: x = {plate_id_position():.2f} mm, "
        f"z = {back_label_effective_z():.2f} mm\n"
        f"Side label size: {side_label_size:.2f} mm\n"
        f"Side label depth: {side_label_depth:.2f} mm\n"
        "Text engraving mode: native SketchText filled glyph cut\n"
        f"Hide label sketches after cut: {hide_label_sketches_after_cut}\n"
        f"Side label z: {side_label_z:.2f} mm\n"
        f"Front text rotation: {front_text_rotation_deg:.0f} deg\n"
        f"Right text rotation: {right_side_text_rotation_deg:.0f} deg\n"
        f"Back text rotation: {back_side_text_rotation_deg:.0f} deg\n"
        f"Front text x offset: {front_text_x_offset:.2f} mm\n"
        f"Right text y offset: {right_text_y_offset:.2f} mm\n"
        f"Back text x offset: {back_text_x_offset:.2f} mm\n"
        f"Front text z offset: {front_text_z_offset:.2f} mm\n"
        f"Right text z offset: {right_text_z_offset:.2f} mm\n"
        f"Back text z offset: {back_text_z_offset:.2f} mm\n"
        f"Component/body: {component_name} / {body_name}\n"
        f"Reserved export filenames: {stl_filename}, {step_filename}\n\n"
        "IMPORTANT: Front labels use the existing working engraving method. "
        "Row labels and plate ID copy that same method on their side faces."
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

        # Create a fresh Fusion design so repeated runs do not mix geometry.
        app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        design = adsk.fusion.Design.cast(app.activeProduct)

        try:
            design.unitsManager.defaultLengthUnits = "mm"
        except Exception:
            # All dimensions still pass explicit mm units where Fusion needs them.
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
