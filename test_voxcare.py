from voxcare import (
    load_data,
    calculate_distance,
    find_nearest_hospital,
    check_voice,
    create_emergency_alert,
    health_assistant,
    medicine_reminder,
    resolve_location_coords,
)


def run_all_tests():
    data = load_data("hospitals.json")
    assert "hospitals" in data and len(data["hospitals"]) >= 1, "Hospitals data missing"

    d = calculate_distance(16.3067, 80.4365, 16.3008, 80.4428)
    assert d >= 0.0, "Distance should be non-negative"

    nearest, dist = find_nearest_hospital(data["hospitals"], 16.3067, 80.4365)
    assert "name" in nearest and dist >= 0.0, "Nearest hospital lookup failed"

    lat, lon, loc_label = resolve_location_coords("Visakhapatnam, AP")
    assert -90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0 and "Visakhapatnam" in loc_label

    assert check_voice("please help me accident") is True
    assert check_voice("hello good morning") is False

    for lang in ["English", "Telugu", "Hindi"]:
        alert = create_emergency_alert(data, "SOS Test", "Guntur, AP", None, None, lang)
        assert "nearest_hospital" in alert
        assert "live_location_link" in alert
        assert len(alert["family_links"]) >= 1

        reply = health_assistant("fever and headache", data, lang)
        assert isinstance(reply, str) and len(reply) > 0

        rem = medicine_reminder("Paracetamol", "8:00 AM", lang)
        assert isinstance(rem, str) and len(rem) > 0

    print("ALL VOXCARE TESTS PASSED SUCCESSFULLY!")


if __name__ == "__main__":
    run_all_tests()
