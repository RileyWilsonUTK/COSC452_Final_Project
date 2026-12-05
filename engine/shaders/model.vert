#version 330

in vec3 in_position;
in vec2 in_uv;
in vec3 in_normal;

uniform mat4 mvp;

out vec3 fragPos;
out vec2 fragUV;
out vec3 fragNormal;

void main() {
    fragPos = in_position;
    fragUV = in_uv;
    fragNormal = in_normal;
    gl_Position = mvp * vec4(in_position, 1.0);
}
