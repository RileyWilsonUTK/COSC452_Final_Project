#version 330

out vec4 fragColor;

in vec3 fragPos;
in vec2 fragUV;
in vec3 fragNormal;

struct Material {
    vec3 diffuse;
    vec3 specular;
    float shininess;
};

uniform Material material;
uniform vec3 lightDir;
uniform float ambientStrength;

// Boost colour saturation while preserving brightness.
vec3 saturate_color(vec3 c, float amount) {
    float luma = dot(c, vec3(0.2126, 0.7152, 0.0722));
    return clamp(mix(vec3(luma), c, amount), 0.0, 1.0);
}

void main() {
    vec3 n = normalize(fragNormal);
    vec3 l = normalize(lightDir);

    float diff = max(dot(n, l), 0.0);

    // Soft toon banding keeps the stylised look but stays bright.
    float soft = smoothstep(0.0, 0.35, diff);
    float banded = mix(soft, diff, 0.5);

    // Gentle hemispheric fill so shadowed sides don't go muddy.
    float sky = 0.5 + 0.5 * n.y;

    vec3 base = saturate_color(material.diffuse, 1.25);
    vec3 lighting = base * (ambientStrength + banded + 0.25 * sky);

    // Warm sun highlight on lit surfaces.
    lighting += base * vec3(0.08, 0.05, 0.0) * diff;

    // Slight rim light to separate models from the ground.
    float rim = pow(1.0 - max(dot(n, vec3(0.0, 1.0, 0.0)), 0.0), 3.0);
    lighting += vec3(0.10) * rim;

    fragColor = vec4(clamp(lighting, 0.0, 1.0), 1.0);
}
