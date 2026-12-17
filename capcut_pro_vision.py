"""CapCut Feature Pack Part 3 (#133-#146): AI Cutout, Matting, Retouch, Relighting & Stabilization.

Implements:
  #133 Smart Brush Manual Matte Refine (Foreground / Background stroke refine)
  #134 Optical Flow Frame Interpolation (Smooth Slow-Mo 2x / 4x via Farneback flow)
  #135 Custom Polygon / Bezier Pen Mask rasterizer
  #136 Animated Mask Path Keyframe interpolator + draft writer
  #137 Face & Skin Retouching (Smooth, Brighten, Teeth Whiten)
  #138 AI Relighting Studio (Directional Spotlight, Rim Light, Ambient Tint)
  #139 Auto-Freeze + Zoom Out Snapshot FX composer
  #140 Planar 4-Corner Screen Replacement homography warp
  #141 Video Stabilization (Minimum Crop / Recommended / Most Stable)
  #142 Directional AI Motion Blur matching velocity
  #143 Video Noise Reduction (Weak / Strong denoiser)
  #144 Multi-face Subject Switcher (Person A / B left-to-right picker)
  #145 Cutout Stroke Outline / Neon Halo around transparent foreground alpha
  #146 Chroma Key Spill Suppression & Alpha Edge Choke distinct from tolerance
"""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image

import capcut_draft_ops as ops
from naifu_zoom_port import ZoomMoment


# #133 Smart Brush Manual Matte Refine
def apply_smart_brush_matte_refine(
    base_mask_u8: np.ndarray,
    fg_strokes: list[tuple[int, int]],
    bg_strokes: list[tuple[int, int]],
    *,
    brush_radius: int = 12,
    feather_px: int = 3,
) -> np.ndarray:
    """Refine a segmentation mask with explicit user Add-Foreground / Erase-Background strokes."""
    mask = np.asarray(base_mask_u8, dtype=np.uint8).copy()
    r = max(2, int(brush_radius))
    for x, y in fg_strokes:
        cv2.circle(mask, (int(x), int(y)), r, 255, -1)
    for x, y in bg_strokes:
        cv2.circle(mask, (int(x), int(y)), r, 0, -1)
    k = max(1, int(feather_px) * 2 + 1)
    return cv2.GaussianBlur(mask, (k, k), 0)


# #134 Optical Flow Frame Interpolation (2x / 4x Smooth Slow-Mo)
def interpolate_frame_pair_optical_flow(
    frame_a: np.ndarray,
    frame_b: np.ndarray,
    t: float,
) -> np.ndarray:
    """Blend frame_a -> frame_b at normalized t in [0,1] using Dense Farneback optical flow."""
    alpha = max(0.0, min(1.0, float(t)))
    if alpha <= 0.01:
        return frame_a.copy()
    if alpha >= 0.99:
        return frame_b.copy()
    ga = cv2.cvtColor(frame_a, cv2.COLOR_BGR2GRAY)
    gb = cv2.cvtColor(frame_b, cv2.COLOR_BGR2GRAY)
    flow = cv2.calcOpticalFlowFarneback(ga, gb, None, 0.5, 3, 15, 3, 5, 1.2, 0)
    h, w = ga.shape[:2]
    grid_y, grid_x = np.mgrid[0:h, 0:w].astype(np.float32)
    map_x_a = grid_x - flow[:, :, 0] * alpha
    map_y_a = grid_y - flow[:, :, 1] * alpha
    map_x_b = grid_x + flow[:, :, 0] * (1.0 - alpha)
    map_y_b = grid_y + flow[:, :, 1] * (1.0 - alpha)
    wa = cv2.remap(frame_a, map_x_a, map_y_a, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    wb = cv2.remap(frame_b, map_x_b, map_y_b, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return cv2.addWeighted(wa, 1.0 - alpha, wb, alpha, 0.0)


def interpolate_slowmo_optical_flow(
    in_mp4: Path,
    out_mp4: Path,
    *,
    factor: int = 2,
    max_frames: int | None = None,
) -> Path:
    """Export an interpolated 2x or 4x smooth slow-motion MP4 clip."""
    cap = cv2.VideoCapture(str(in_mp4))
    if not cap.isOpened():
        raise RuntimeError(f"Could not open video: {in_mp4}")
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 720)
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 1280)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    writer = cv2.VideoWriter(str(out_mp4), cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
    mult = max(2, min(4, int(factor)))

    ok, prev = cap.read()
    count = 0
    try:
        while ok:
            if max_frames and count >= max_frames:
                break
            writer.write(prev)
            ok2, nxt = cap.read()
            if not ok2:
                break
            for sub in range(1, mult):
                writer.write(interpolate_frame_pair_optical_flow(prev, nxt, sub / float(mult)))
            prev = nxt
            ok = True
            count += 1
    finally:
        cap.release()
        writer.release()
    return out_mp4


# #135 & #136 Custom Polygon Mask Rasterizer + Animated Path Keyframes
def rasterize_polygon_mask(
    width: int,
    height: int,
    norm_points: list[tuple[float, float]],
    *,
    feather: float = 0.05,
    invert: bool = False,
) -> np.ndarray:
    """Rasterize normalized [(x_0_1, y_0_1), ...] polygon vertices into float32 [0..1] alpha matte."""
    w, h = max(4, int(width)), max(4, int(height))
    mask = np.zeros((h, w), dtype=np.uint8)
    if len(norm_points) >= 3:
        pts = np.array([[int(round(px * w)), int(round(py * h))] for px, py in norm_points], dtype=np.int32)
        cv2.fillPoly(mask, [pts], 255)
    else:
        mask[:, :] = 255
    if invert:
        mask = 255 - mask
    k = max(1, int(round(float(feather) * min(w, h) * 0.25)) * 2 + 1)
    if k > 1:
        mask = cv2.GaussianBlur(mask, (k, k), 0)
    return (mask.astype(np.float32) / 255.0)


def evaluate_animated_mask_at(keyframes: list[dict[str, float]], t_sec: float) -> dict[str, float]:
    """Interpolate animated mask properties {time, x, y, width, height, rotation, feather}."""
    if not keyframes:
        return {"x": 0.5, "y": 0.5, "width": 0.5, "height": 0.5, "rotation": 0.0, "feather": 0.06}
    ordered = sorted(keyframes, key=lambda d: float(d.get("time", 0.0)))
    t = float(t_sec)
    if t <= float(ordered[0].get("time", 0.0)):
        return dict(ordered[0])
    if t >= float(ordered[-1].get("time", 0.0)):
        return dict(ordered[-1])
    for i in range(len(ordered) - 1):
        a, b = ordered[i], ordered[i + 1]
        ta, tb = float(a.get("time", 0.0)), float(b.get("time", 0.0))
        if ta <= t <= tb:
            u = (t - ta) / max(1e-6, tb - ta)
            # Smoothstep easing for organic mask motion
            s = u * u * (3.0 - 2.0 * u)
            out: dict[str, float] = {}
            for k in ("x", "y", "width", "height", "rotation", "feather"):
                va = float(a.get(k, 0.5 if k in ("x", "y", "width", "height") else 0.0))
                vb = float(b.get(k, va))
                out[k] = round(va + s * (vb - va), 4)
            return out
    return dict(ordered[-1])


# #137 Face & Skin Retouching
def apply_face_skin_retouch_bgr(
    frame_bgr: np.ndarray,
    *,
    smooth: float = 0.45,
    brighten: float = 0.18,
    teeth_whiten: float = 0.20,
) -> np.ndarray:
    """Fast real-time skin smoothing, midtone glow & cool highlight brighten."""
    out = frame_bgr.astype(np.float32)
    sm = max(0.0, min(1.0, float(smooth)))
    br = max(0.0, min(1.0, float(brighten)))
    tw = max(0.0, min(1.0, float(teeth_whiten)))

    if sm > 0.01:
        bil = cv2.bilateralFilter(frame_bgr, d=9, sigmaColor=25.0 + 45.0 * sm, sigmaSpace=12.0).astype(np.float32)
        ycrcb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2YCrCb)
        skin = ((ycrcb[:, :, 1] >= 133) & (ycrcb[:, :, 1] <= 173) & (ycrcb[:, :, 2] >= 77) & (ycrcb[:, :, 2] <= 127)).astype(np.float32)
        skin = cv2.GaussianBlur(skin, (11, 11), 0)[:, :, None] * (0.75 * sm)
        out = out * (1.0 - skin) + bil * skin

    if br > 0.01:
        out = out * (1.0 + 0.15 * br) + (12.0 * br)

    if tw > 0.01:
        # Subtle blue lift / yellow desaturation on bright neutral regions
        hsv = cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_BGR2HSV).astype(np.float32)
        hi_neutral = ((hsv[:, :, 2] > 165) & (hsv[:, :, 1] < 85)).astype(np.float32)
        hsv[:, :, 1] *= 1.0 - 0.35 * tw * hi_neutral
        hsv[:, :, 2] = np.clip(hsv[:, :, 2] * (1.0 + 0.08 * tw * hi_neutral), 0, 255)
        out = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR).astype(np.float32)

    return np.clip(out, 0, 255).astype(np.uint8)


# #138 AI Relighting Studio (Virtual Directional Spotlight + Rim + Ambient)
def apply_ai_relight_bgr(
    frame_bgr: np.ndarray,
    *,
    light_x: float = -0.35,
    light_y: float = -0.35,
    spot_intensity: float = 0.45,
    rim_intensity: float = 0.25,
    tint_bgr: tuple[int, int, int] = (200, 230, 255),
) -> np.ndarray:
    h, w = frame_bgr.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx / max(1.0, w - 1)) * 2.0 - 1.0
    ny = (yy / max(1.0, h - 1)) * 2.0 - 1.0
    dist = np.sqrt((nx - float(light_x)) ** 2 + (ny - float(light_y)) ** 2)
    spot = np.exp(-1.8 * dist * dist) * max(0.0, float(spot_intensity))

    gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
    edges = cv2.Sobel(gray, cv2.CV_32F, 1, 1, ksize=3)
    rim = np.clip(np.abs(edges) * 1.4, 0.0, 1.0) * max(0.0, float(rim_intensity))

    gain = (1.0 - 0.18 * float(spot_intensity)) + spot + rim
    tint = np.array(tint_bgr, dtype=np.float32).reshape(1, 1, 3) / 255.0
    lit = frame_bgr.astype(np.float32) * (gain[:, :, None] * (0.7 + 0.3 * tint))
    return np.clip(lit, 0, 255).astype(np.uint8)


# #140 Planar 4-Corner Screen Replacement Tracking
def warp_planar_screen_replacement(
    bg_bgr: np.ndarray,
    insert_bgr: np.ndarray,
    dst_quad_norm: list[tuple[float, float]],
) -> np.ndarray:
    """Perspective-warp insert_bgr onto 4 normalized screen corners [(tl),(tr),(br),(bl)] on bg_bgr."""
    if len(dst_quad_norm) != 4:
        raise ValueError("dst_quad_norm must contain 4 points: TL, TR, BR, BL.")
    bh, bw = bg_bgr.shape[:2]
    ih, iw = insert_bgr.shape[:2]
    src_pts = np.array([[0, 0], [iw - 1, 0], [iw - 1, ih - 1], [0, ih - 1]], dtype=np.float32)
    dst_pts = np.array([[px * bw, py * bh] for px, py in dst_quad_norm], dtype=np.float32)
    H = cv2.getPerspectiveTransform(src_pts, dst_pts)
    warped = cv2.warpPerspective(insert_bgr, H, (bw, bh), flags=cv2.INTER_LINEAR)
    mask = np.zeros((bh, bw), dtype=np.uint8)
    cv2.fillPoly(mask, [dst_pts.astype(np.int32)], 255)
    mask_3 = (mask.astype(np.float32) / 255.0)[:, :, None]
    out = bg_bgr.astype(np.float32) * (1.0 - mask_3) + warped.astype(np.float32) * mask_3
    return np.clip(out, 0, 255).astype(np.uint8)


# #141 Video Stabilization (Minimum Crop / Recommended / Most Stable)
def stabilize_video_smooth(
    in_mp4: Path,
    out_mp4: Path,
    *,
    mode: str = "recommended",
) -> Path:
    """Smooth camera shake across Minimum Crop / Recommended / Most Stable modes."""
    radius_map = {"minimum": 8, "minimum crop": 8, "recommended": 20, "most stable": 36}
    rad = radius_map.get(str(mode or "recommended").lower(), 20)
    cap = cv2.VideoCapture(str(in_mp4))
    if not cap.isOpened():
        raise RuntimeError(f"Could not open video: {in_mp4}")
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 720)
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 1280)

    frames: list[np.ndarray] = []
    ok, frm = cap.read()
    while ok:
        frames.append(frm)
        ok, frm = cap.read()
    cap.release()
    if len(frames) < 2:
        out_mp4.parent.mkdir(parents=True, exist_ok=True)
        writer = cv2.VideoWriter(str(out_mp4), cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
        for f in frames:
            writer.write(f)
        writer.release()
        return out_mp4

    transforms = np.zeros((len(frames) - 1, 3), dtype=np.float32)  # dx, dy, da
    prev_gray = cv2.cvtColor(frames[0], cv2.COLOR_BGR2GRAY)
    for i in range(1, len(frames)):
        cur_gray = cv2.cvtColor(frames[i], cv2.COLOR_BGR2GRAY)
        pts = cv2.goodFeaturesToTrack(prev_gray, maxCorners=120, qualityLevel=0.01, minDistance=20)
        if pts is not None and len(pts) >= 6:
            nxt_pts, st, _ = cv2.calcOpticalFlowPyrLK(prev_gray, cur_gray, pts, None)
            good = st.ravel() == 1
            if np.sum(good) >= 6:
                m, _ = cv2.estimateAffinePartial2D(pts[good], nxt_pts[good])
                if m is not None:
                    transforms[i - 1] = [m[0, 2], m[1, 2], np.arctan2(m[1, 0], m[0, 0])]
        prev_gray = cur_gray

    traj = np.cumsum(transforms, axis=0)
    smoothed = np.copy(traj)
    for c in range(3):
        k = min(len(traj), rad * 2 + 1)
        if k >= 3:
            kernel = np.ones(k, dtype=np.float32) / float(k)
            pad = np.pad(traj[:, c], rad, mode="edge")
            smoothed[:, c] = np.convolve(pad, kernel, mode="valid")[: len(traj)]
    diff = smoothed - traj
    new_transforms = transforms + diff

    crop_scale = 1.04 if rad <= 10 else (1.07 if rad <= 22 else 1.12)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    writer = cv2.VideoWriter(str(out_mp4), cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))
    try:
        writer.write(frames[0])
        for i in range(len(new_transforms)):
            dx, dy, da = new_transforms[i]
            m = np.array(
                [[np.cos(da), -np.sin(da), dx], [np.sin(da), np.cos(da), dy]],
                dtype=np.float32,
            )
            stab = cv2.warpAffine(frames[i + 1], m, (w, h), borderMode=cv2.BORDER_REPLICATE)
            # Subtle crop scale hides stabilized border edges
            cz = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), 0.0, crop_scale)
            stab = cv2.warpAffine(stab, cz, (w, h))
            writer.write(stab)
    finally:
        writer.release()
    return out_mp4


# #142 Motion Blur & #143 Video Noise Reduction
def apply_directional_motion_blur_bgr(
    frame_bgr: np.ndarray,
    *,
    angle_deg: float = 0.0,
    strength: float = 0.35,
) -> np.ndarray:
    k = max(3, int(round(3 + 18 * max(0.0, min(1.0, float(strength))))))
    if k % 2 == 0:
        k += 1
    kern = np.zeros((k, k), dtype=np.float32)
    kern[k // 2, :] = 1.0 / float(k)
    rot = cv2.getRotationMatrix2D((k / 2.0 - 0.5, k / 2.0 - 0.5), float(angle_deg), 1.0)
    kern = cv2.warpAffine(kern, rot, (k, k))
    s = float(kern.sum())
    if s > 1e-6:
        kern /= s
    return cv2.filter2D(frame_bgr, -1, kern)


def apply_video_denoise_bgr(frame_bgr: np.ndarray, *, level: str = "weak") -> np.ndarray:
    lvl = str(level or "weak").strip().lower()
    if lvl == "strong":
        return cv2.fastNlMeansDenoisingColored(frame_bgr, None, h=6, hColor=6, templateWindowSize=7, searchWindowSize=15)
    return cv2.bilateralFilter(frame_bgr, d=7, sigmaColor=22, sigmaSpace=7)


# #144 Multi-face Subject Switcher
def detect_faces_sorted_x(frame_bgr: np.ndarray) -> list[dict[str, Any]]:
    """Detect faces left->right so Multi-Subject Switcher picks Person A vs Person B cleanly (#144)."""
    cascade_p = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
    gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape[:2]
    faces_raw = []
    if cascade_p.exists():
        clf = cv2.CascadeClassifier(str(cascade_p))
        faces_raw = clf.detectMultiScale(gray, scaleFactor=1.15, minNeighbors=4, minSize=(36, 36))
    items = []
    for idx, (fx, fy, fw, fh) in enumerate(sorted(faces_raw, key=lambda r: int(r[0]))):
        cx_norm = round(((fx + fw * 0.5) / max(1.0, w)) * 2.0 - 1.0, 3)
        cy_norm = round(1.0 - ((fy + fh * 0.5) / max(1.0, h)) * 2.0, 3)
        items.append({"label": f"Person {chr(65 + idx)}", "cx_norm": cx_norm, "cy_norm": cy_norm, "box": [int(fx), int(fy), int(fw), int(fh)]})
    return items


# #145 Cutout Stroke Outline / Halo & #146 Green Spill Suppress + Edge Choke
def add_cutout_stroke_outline_bgra(
    bgra: np.ndarray,
    *,
    stroke_px: int = 8,
    color_rgba: tuple[int, int, int, int] = (248, 250, 252, 255),
) -> np.ndarray:
    """Wrap segmented BGRA cutout in a crisp sticker/neon contour halo (#145)."""
    src = np.asarray(bgra, dtype=np.uint8)
    alpha = src[:, :, 3]
    px = max(1, int(stroke_px))
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (px * 2 + 1, px * 2 + 1))
    dilated = cv2.dilate(alpha, k, iterations=1)
    ring = np.clip(dilated.astype(np.int16) - alpha.astype(np.int16), 0, 255).astype(np.uint8)

    out = src.copy()
    fg_frac = (alpha.astype(np.float32) / 255.0)[:, :, None]
    r_frac = (ring.astype(np.float32) / 255.0)[:, :, None]
    stroke_bgr = np.array([color_rgba[2], color_rgba[1], color_rgba[0]], dtype=np.float32).reshape(1, 1, 3)
    comp_rgb = src[:, :, :3].astype(np.float32) * fg_frac + stroke_bgr * r_frac * (1.0 - fg_frac)
    out[:, :, :3] = np.clip(comp_rgb, 0, 255).astype(np.uint8)
    out[:, :, 3] = np.maximum(alpha, ring)
    return out


def apply_chroma_spill_and_choke_bgra(
    bgra: np.ndarray,
    *,
    spill_suppress: float = 0.50,
    choke_px: int = 1,
) -> np.ndarray:
    """Suppress green/cyan spill along foreground fringe and choke alpha matte inward (#146)."""
    out = np.asarray(bgra, dtype=np.uint8).copy()
    alpha = out[:, :, 3]
    cp = max(0, int(choke_px))
    if cp > 0:
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (cp * 2 + 1, cp * 2 + 1))
        alpha = cv2.erode(alpha, k, iterations=1)
        out[:, :, 3] = alpha

    sp = max(0.0, min(1.0, float(spill_suppress)))
    if sp > 0.01:
        b = out[:, :, 0].astype(np.float32)
        g = out[:, :, 1].astype(np.float32)
        r = out[:, :, 2].astype(np.float32)
        avg_rb = 0.5 * (r + b)
        excess = np.maximum(0.0, g - avg_rb)
        out[:, :, 1] = np.clip(g - excess * sp, 0, 255).astype(np.uint8)
    return out


# #139 Auto-Freeze + Zoom Out Snapshot FX composer
def apply_auto_freeze_snapshot_fx(
    draft_dir: Path,
    freeze_at_sec: float,
    *,
    hold_sec: float = 1.4,
    headline: str = "FREEZE",
) -> dict[str, Any]:
    """Capture frame at freeze_at_sec -> stylized still card + shutter SFX + zoom punch (#139)."""
    info = ops.get_primary_video_info(draft_dir)
    mp = info.get("media_path")
    if not mp or not Path(mp).exists():
        raise FileNotFoundError(f"Primary video missing: {mp}")

    cap = cv2.VideoCapture(str(mp))
    cap.set(cv2.CAP_PROP_POS_MSEC, max(0.0, float(freeze_at_sec)) * 1000.0)
    ok, frm = cap.read()
    cap.release()
    if not ok or frm is None:
        raise RuntimeError(f"Could not capture freeze frame at {freeze_at_sec:.2f}s")

    bdir = ops._backup_dir(draft_dir) / "freeze_snapshots"
    bdir.mkdir(parents=True, exist_ok=True)
    snap_png = bdir / f"freeze_{uuid.uuid4().hex[:8]}.png"
    # Stylized crisp paper border frame
    rgb = cv2.cvtColor(frm, cv2.COLOR_BGR2RGB)
    pil = Image.fromarray(rgb)
    framed = Image.new("RGBA", (pil.width + 24, pil.height + 24), (248, 250, 252, 255))
    framed.paste(pil, (12, 12))
    framed.save(snap_png)

    s0 = max(0.0, float(freeze_at_sec))
    e0 = s0 + max(0.4, float(hold_sec))
    ov = ops.add_overlay_image_to_draft(
        draft_dir,
        snap_png,
        s0,
        e0,
        pos_x=0.0,
        pos_y=0.0,
        scale=0.88,
        rotation=-3.0,
        render_index=14650,
        track_name="studio_freeze_snapshot",
    )
    txt = ops.add_text_overlay_to_draft(
        draft_dir,
        headline,
        s0,
        e0,
        pos_y=0.38,
        size=12.0,
        color_hex="#F8FAFC",
        bg_hex="#0F172A",
        track_name="studio_freeze_label",
    )
    ops.apply_naifu_zooms(
        draft_dir,
        [ZoomMoment(start=s0, end=e0, peak_db=-10.0, words=headline, move_style="punch")],
        amount_pct=116.0,
        camera_pull=False,
    )
    return {"ok": True, "snapshot_png": str(snap_png), "overlay": ov, "label": txt}
