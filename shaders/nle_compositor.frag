in vec2 v_uv;
in vec2 v_screen_uv;
out vec4 FragColor;

uniform sampler2D u_tex;
uniform vec2 u_texel_size;
uniform float u_aspect;
uniform float u_time;

// Camera Transform (CapCut normalized space: +Y is up)
uniform vec2 u_pos;
uniform vec2 u_scale;
uniform float u_rot_rad;
uniform float u_alpha;

// Split Before/After Wipe
uniform int u_split_enabled;
uniform float u_split_ratio;

// Chroma Key (mirrors CapCut Resources/Chroma shader parameters)
uniform int u_chroma_on;
uniform vec3 u_chroma_color;
uniform float u_chroma_intensity;
uniform float u_chroma_shadow;
uniform float u_chroma_edge;
uniform float u_chroma_spill;

// Analytical SDF Mask (0=none, 1=linear/split, 2=mirror, 3=circle, 4=rect, 5=heart)
uniform int u_mask_shape;
uniform vec2 u_mask_center;
uniform vec2 u_mask_size;
uniform float u_mask_rot_rad;
uniform float u_mask_feather;
uniform float u_mask_round;
uniform int u_mask_invert;

// Color Adjust / LUT / Vignette
uniform float u_brightness;
uniform float u_contrast;
uniform float u_saturation;
uniform float u_temperature;
uniform float u_tint;
uniform float u_fade;
uniform float u_vignette;
uniform float u_sharpen;

// Live Preview FX Shaders (0=none,1=blur,2=glow,3=chromatic,4=glitch,5=neon,6=vignette,7=mirror,8=flash,9=grain)
uniform int u_fx_mode;
uniform float u_fx_intensity;

float hash12(vec2 p) {
    vec3 p3 = fract(vec3(p.xyx) * 0.1031);
    p3 += dot(p3, p3.yzx + 33.33);
    return fract((p3.x + p3.y) * p3.z);
}

vec2 transform_uv(vec2 uv) {
    // Convert top-down v_uv [0..1] into centered Y-up coordinates [-0.5..0.5]
    vec2 p = vec2(uv.x - 0.5, 0.5 - uv.y);
    p -= u_pos * 0.5;
    float c = cos(-u_rot_rad);
    float s = sin(-u_rot_rad);
    p = vec2(p.x * u_aspect, p.y);
    p = vec2(p.x * c - p.y * s, p.x * s + p.y * c);
    p = vec2(p.x / max(0.01, u_aspect), p.y);
    p /= max(vec2(0.05), u_scale);
    return vec2(p.x + 0.5, 0.5 - p.y);
}

vec3 sample_fx(vec2 uv) {
    if (u_fx_mode == 7) { // mirror
        vec2 muv = vec2(uv.x > 0.5 ? (1.0 - uv.x) : uv.x, uv.y);
        return texture(u_tex, muv).rgb;
    }
    if (u_fx_mode == 1) { // blur (9-tap Gaussian proxy)
        float rad = mix(1.0, 5.5, clamp(u_fx_intensity, 0.0, 1.0));
        vec2 o = u_texel_size * rad;
        vec3 acc = texture(u_tex, uv).rgb * 0.24;
        acc += texture(u_tex, uv + vec2( o.x,  0.0)).rgb * 0.12;
        acc += texture(u_tex, uv + vec2(-o.x,  0.0)).rgb * 0.12;
        acc += texture(u_tex, uv + vec2( 0.0,  o.y)).rgb * 0.12;
        acc += texture(u_tex, uv + vec2( 0.0, -o.y)).rgb * 0.12;
        acc += texture(u_tex, uv + vec2( o.x,  o.y)).rgb * 0.07;
        acc += texture(u_tex, uv + vec2(-o.x,  o.y)).rgb * 0.07;
        acc += texture(u_tex, uv + vec2( o.x, -o.y)).rgb * 0.07;
        acc += texture(u_tex, uv + vec2(-o.x, -o.y)).rgb * 0.07;
        return acc;
    }
    if (u_fx_mode == 2) { // glow / tyndall bloom
        float rad = mix(2.0, 8.0, clamp(u_fx_intensity, 0.0, 1.0));
        vec2 o = u_texel_size * rad;
        vec3 base = texture(u_tex, uv).rgb;
        vec3 soft = (
            texture(u_tex, uv + vec2( o.x,  o.y)).rgb +
            texture(u_tex, uv + vec2(-o.x,  o.y)).rgb +
            texture(u_tex, uv + vec2( o.x, -o.y)).rgb +
            texture(u_tex, uv + vec2(-o.x, -o.y)).rgb
        ) * 0.25;
        return clamp(base * 0.72 + soft * 0.56 + 0.03, 0.0, 1.0);
    }
    if (u_fx_mode == 3) { // chromatic split
        float off = mix(0.002, 0.018, clamp(u_fx_intensity, 0.0, 1.0));
        float r = texture(u_tex, uv + vec2(off, 0.0)).r;
        float g = texture(u_tex, uv).g;
        float b = texture(u_tex, uv - vec2(off, 0.0)).b;
        return vec3(r, g, b);
    }
    if (u_fx_mode == 4) { // glitch bands
        float band = floor(uv.y * 18.0 + u_time * 4.0);
        float jitter = (hash12(vec2(band, floor(u_time * 12.0))) - 0.5) * 0.06 * u_fx_intensity;
        vec2 guv = vec2(clamp(uv.x + jitter, 0.0, 1.0), uv.y);
        float shift = 0.008 * u_fx_intensity;
        return vec3(
            texture(u_tex, guv + vec2(shift, 0.0)).r,
            texture(u_tex, guv).g,
            texture(u_tex, guv - vec2(shift, 0.0)).b
        );
    }
    if (u_fx_mode == 5) { // neon edge
        vec2 o = u_texel_size * 2.0;
        vec3 c = texture(u_tex, uv).rgb;
        vec3 dx = texture(u_tex, uv + vec2(o.x, 0.0)).rgb - texture(u_tex, uv - vec2(o.x, 0.0)).rgb;
        vec3 dy = texture(u_tex, uv + vec2(0.0, o.y)).rgb - texture(u_tex, uv - vec2(0.0, o.y)).rgb;
        float edge = clamp(length(dx) + length(dy), 0.0, 1.0);
        vec3 neon = vec3(0.22, 0.85, 1.0) * edge * (1.2 + u_fx_intensity);
        return clamp(c * 0.55 + neon, 0.0, 1.0);
    }
    if (u_fx_mode == 8) { // flash / whiteout pulse
        vec3 c = texture(u_tex, uv).rgb;
        float pulse = 0.35 + 0.45 * abs(sin(u_time * 4.5));
        return mix(c, vec3(1.0), clamp(pulse * u_fx_intensity, 0.0, 0.92));
    }
    return texture(u_tex, uv).rgb;
}

float eval_mask_alpha(vec2 uv) {
    if (u_mask_shape == 0) {
        return 1.0;
    }
    // Centered coordinates with Y-up in [-1..1]
    vec2 p = vec2(uv.x * 2.0 - 1.0, (1.0 - uv.y) * 2.0 - 1.0) - u_mask_center;
    float c = cos(-u_mask_rot_rad);
    float s = sin(-u_mask_rot_rad);
    vec2 pa = vec2(p.x * u_aspect, p.y);
    pa = vec2(pa.x * c - pa.y * s, pa.x * s + pa.y * c);
    vec2 half_sz = max(vec2(0.02), vec2(u_mask_size.x * u_aspect, u_mask_size.y));

    float dist = 0.0;
    if (u_mask_shape == 1) { // linear split
        dist = -pa.y;
    } else if (u_mask_shape == 2) { // mirror band
        dist = abs(pa.y) - half_sz.y;
    } else if (u_mask_shape == 3) { // circle
        float rad = min(half_sz.x, half_sz.y);
        dist = length(pa) - rad;
    } else if (u_mask_shape == 5) { // heart
        vec2 hp = pa / max(0.05, min(half_sz.x, half_sz.y) * 1.15);
        hp.y -= 0.15;
        hp.x = abs(hp.x);
        float a = atan(hp.x, hp.y);
        float hr = length(hp);
        float heart_d = hr - (0.62 + 0.18 * sin(a) - 0.12 * cos(2.0 * a));
        dist = heart_d * min(half_sz.x, half_sz.y);
    } else { // rounded rectangle
        vec2 b = max(vec2(0.02), half_sz - vec2(u_mask_round));
        vec2 q = abs(pa) - b;
        dist = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - u_mask_round;
    }

    float f = max(0.004, u_mask_feather * 0.45);
    float m = 1.0 - smoothstep(-f, f, dist);
    return (u_mask_invert != 0) ? (1.0 - m) : m;
}

vec3 rgb_to_ycbcr(vec3 c) {
    float y = dot(c, vec3(0.299, 0.587, 0.114));
    float cb = (c.b - y) * 0.564 + 0.5;
    float cr = (c.r - y) * 0.713 + 0.5;
    return vec3(y, cb, cr);
}

void main() {
    vec2 uv = transform_uv(v_uv);
    bool in_bounds = (uv.x >= 0.0 && uv.x <= 1.0 && uv.y >= 0.0 && uv.y <= 1.0);
    if (!in_bounds) {
        FragColor = vec4(0.05, 0.06, 0.08, 1.0);
        return;
    }

    // Raw unmodified pixel for BEFORE split wipe
    vec3 raw_rgb = texture(u_tex, v_uv).rgb;
    if (u_split_enabled != 0 && v_screen_uv.x < u_split_ratio) {
        FragColor = vec4(raw_rgb, 1.0);
        return;
    }

    vec3 col = sample_fx(uv);

    // Optional unsharp clarity
    if (u_sharpen > 0.01) {
        vec3 blur_tap = (
            texture(u_tex, uv + vec2( u_texel_size.x, 0.0)).rgb +
            texture(u_tex, uv - vec2( u_texel_size.x, 0.0)).rgb +
            texture(u_tex, uv + vec2(0.0,  u_texel_size.y)).rgb +
            texture(u_tex, uv - vec2(0.0,  u_texel_size.y)).rgb
        ) * 0.25;
        col = clamp(col + (col - blur_tap) * (u_sharpen * 1.4), 0.0, 1.0);
    }

    // Color grading adjust (Brightness / Contrast / Sat / Temp / Tint / Fade)
    col = clamp(col + vec3(u_brightness * 0.45), 0.0, 1.0);
    col = clamp((col - 0.5) * max(0.05, u_contrast) + 0.5, 0.0, 1.0);
    float luma = dot(col, vec3(0.299, 0.587, 0.114));
    col = mix(vec3(luma), col, max(0.0, u_saturation));
    col.r = clamp(col.r + u_temperature * 0.18, 0.0, 1.0);
    col.b = clamp(col.b - u_temperature * 0.18, 0.0, 1.0);
    col.g = clamp(col.g + u_tint * 0.14, 0.0, 1.0);
    if (u_fade > 0.001) {
        col = mix(col, max(col, vec3(0.08, 0.085, 0.095)), clamp(u_fade, 0.0, 1.0));
    }

    // Vignette & Film Grain
    float vig_amt = max(u_vignette, (u_fx_mode == 6) ? (0.45 + 0.45 * u_fx_intensity) : 0.0);
    if (vig_amt > 0.01) {
        vec2 vc = v_screen_uv * 2.0 - 1.0;
        float vd = dot(vc, vc);
        col *= clamp(1.05 - vd * vig_amt * 0.65, 0.15, 1.0);
    }
    if (u_fx_mode == 9) { // film grain
        float gn = (hash12(v_screen_uv * 512.0 + vec2(u_time * 37.0)) - 0.5) * 0.16 * u_fx_intensity;
        col = clamp(col + vec3(gn), 0.0, 1.0);
    }

    // Chroma Key matte
    float matte = 1.0;
    if (u_chroma_on != 0) {
        vec3 kc = rgb_to_ycbcr(u_chroma_color);
        vec3 px = rgb_to_ycbcr(col);
        float c_dist = distance(px.yz, kc.yz);
        float thr = mix(0.03, 0.34, clamp(u_chroma_intensity, 0.0, 1.0));
        float edge = mix(0.015, 0.18, clamp(u_chroma_edge, 0.0, 1.0));
        matte *= smoothstep(thr, thr + edge, c_dist + (1.0 - px.x) * u_chroma_shadow * 0.12);
        // Spill suppression toward luma
        float spill_fac = clamp(1.0 - c_dist / max(0.01, thr + 0.12), 0.0, 1.0) * u_chroma_spill;
        col = mix(col, vec3(luma), spill_fac * 0.65);
    }

    // Mask SDF matte
    matte *= eval_mask_alpha(uv);
    float total_alpha = clamp(matte * u_alpha, 0.0, 1.0);

    // Subtle editor checkerboard where alpha < 1
    vec2 chk_cell = floor(v_screen_uv * vec2(18.0, 32.0));
    float chk = mod(chk_cell.x + chk_cell.y, 2.0);
    vec3 bg = mix(vec3(0.08, 0.09, 0.11), vec3(0.13, 0.145, 0.17), chk);
    vec3 final_rgb = mix(bg, col, total_alpha);

    FragColor = vec4(final_rgb, 1.0);
}
