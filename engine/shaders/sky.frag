#version 330
out vec4 fragColor;

in vec2 uv;

uniform vec3 topColor;
uniform vec3 bottomColor;

void main() {
    vec3 col = mix(bottomColor, topColor, uv.y);
    fragColor = vec4(col, 1.0);
}
