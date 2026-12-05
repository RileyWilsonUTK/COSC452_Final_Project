#version 330
out vec4 fragColor;

uniform vec3 color;
uniform vec3 outlineColor;
uniform float outlineWidth;

in vec3 fragPos;

void main() {
    vec3 n = normalize(cross(dFdx(fragPos), dFdy(fragPos)));
    vec3 an = abs(n);

    vec2 uv;
    if (an.x > an.y && an.x > an.z) {
        uv = fragPos.yz;
    } else if (an.y > an.x && an.y > an.z) {
        uv = fragPos.xz;
    } else {
        uv = fragPos.xy;
    }

    float edgeDist = max(abs(uv.x), abs(uv.y));
    float halfCube = 0.5;
    float outline = smoothstep(halfCube - outlineWidth, halfCube, edgeDist);

    // Subtle face-dependent shading so the blocky top/sides read distinctly.
    float topLight = dot(n, normalize(vec3(0.35, 1.0, 0.45)));
    vec3 shaded = color * (0.9 + 0.12 * topLight);

    vec3 finalColor = mix(shaded, outlineColor, outline);
    fragColor = vec4(finalColor, 1.0);
}
