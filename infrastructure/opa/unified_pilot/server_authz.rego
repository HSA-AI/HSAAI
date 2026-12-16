package system.authz
default allow = false

allow {
    input.method == "POST"
    input.path == ["v1", "data", "hsaai", "unified_pilot", "allow"]
}
allow {
    input.method == "GET"
    input.path == ["health"]
}
