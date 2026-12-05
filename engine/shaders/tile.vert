#version 330

in vec3 in_position;
uniform mat4 mvp;

out vec3 fragPos;

void main() {
    fragPos = in_position;
    gl_Position = mvp * vec4(in_position, 1.0);
}
