from lcri_ready.schemas import Inventory, Material, Provenance, ServiceLine, WaterSystem


def test_inventory_roundtrip():
    inv = Inventory(
        system=WaterSystem(pws_id="PA0000000", name="Demo", population_served=1200),
        lines=[ServiceLine(line_id="1", address="1 Main St")],
    )
    assert inv.lines[0].utility_side == Material.UNKNOWN
    assert inv.system.provenance == Provenance.SYNTHETIC
    assert Inventory.model_validate_json(inv.model_dump_json()) == inv
