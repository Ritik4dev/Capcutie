layout(location = 0) in vec2 a_pos;
layout(location = 1) in vec2 a_uv;

uniform vec2 u_viewport_scale;

out vec2 v_uv;
out vec2 v_screen_uv;

void main() {
    gl_Position = vec4(a_pos * u_viewport_scale, 0.0, 1.0);
    v_uv = a_uv;
    v_screen_uv = a_uv;
}
