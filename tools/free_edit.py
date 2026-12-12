"""Generate the one-day division designer discount for the player country."""


# HOI4 1.20.2: sub_units with a group in common/units/*.txt. All IDs also
# occur under unit_<Unit>_design_cost_factor in modifiers_documentation.md.
LAND_UNITS = (
    # infantry
    "bicycle_battalion", "fake_intel_unit", "hq_infantry", "hq_paratrooper",
    "infantry", "irregular_infantry", "marine", "marine_commando", "militia",
    "mountaineers", "paratrooper", "penal_battalion", "ranger_battalion",
    # mobile
    "amphibious_mechanized", "armored_car", "bus", "camelry", "cavalry",
    "hq_armored_car", "hq_motorized", "mechanized", "motorized",
    # armor
    "amphibious_armor", "amphibious_heavy_armor", "amphibious_light_armor",
    "amphibious_medium_armor", "heavy_armor", "hq_heavy_armor", "hq_light_armor",
    "hq_medium_armor", "light_armor", "medium_armor", "modern_armor",
    # combat_support
    "anti_air_brigade", "anti_tank_brigade", "artillery_brigade",
    "rocket_artillery_brigade",
    # mobile_combat_support
    "mot_anti_air_brigade", "mot_anti_tank_brigade", "mot_artillery_brigade",
    "mot_rocket_artillery_brigade", "motorized_rocket_brigade",
    # armor_combat_support
    "heavy_sp_anti_air_brigade", "heavy_sp_artillery_brigade",
    "heavy_tank_destroyer_brigade", "light_sp_anti_air_brigade",
    "light_sp_artillery_brigade", "light_tank_destroyer_brigade",
    "medium_sp_anti_air_brigade", "medium_sp_artillery_brigade",
    "medium_tank_destroyer_brigade", "modern_sp_anti_air_brigade",
    "modern_sp_artillery_brigade", "modern_tank_destroyer_brigade",
    # support
    "airborne_light_armor", "anti_air", "anti_air_battery", "anti_tank",
    "anti_tank_battery", "armored_car_recon", "armored_engineer",
    "armored_maintenance", "armored_signal", "artillery", "assault_engineer",
    "blackshirt_assault_battalion", "elephantry", "engineer", "field_guns",
    "field_hospital", "fire_support", "heavy_flame_tank",
    "heavy_sp_anti_air_support", "heavy_tank_destroyer_support",
    "helicopter_brigade", "helicopter_field_hospital", "helicopter_recon",
    "helicopter_transport", "hq_air_liaison", "hq_engineer", "hq_field_hospital",
    "hq_logistics", "hq_maintenance", "hq_military_police", "hq_naval_liaison",
    "hq_recon", "hq_signal", "hq_specops", "hq_support_company",
    "jungle_pioneers_support", "land_cruiser", "light_flame_tank",
    "light_sp_anti_air_support", "light_tank_destroyer_support",
    "light_tank_recon", "logistics_company", "long_range_patrol_support",
    "maintenance_company", "medium_flame_tank", "medium_sp_anti_air_support",
    "medium_tank_destroyer_support", "military_police",
    "modern_sp_anti_air_support", "modern_tank_destroyer_support",
    "mot_fire_support", "mot_recon", "motorized_military_police",
    "northern_territory_recon_support", "pioneer_support", "rangers_support",
    "recon", "rocket_artillery", "rocket_battery",
    "self_propelled_super_heavy_artillery", "signal_company",
    "sturmtruppe_battalion", "super_heavy_armor", "super_heavy_artillery",
    "super_heavy_sp_anti_air_brigade", "super_heavy_sp_artillery_brigade",
    "super_heavy_tank_destroyer_brigade", "winter_logistics_support",
)


def modifiers() -> str:
    """Return the country modifier definition for common/dynamic_modifiers."""
    discounts = "".join(
        f"\tunit_{unit}_design_cost_factor = -1\n" for unit in LAND_UNITS
    )
    return "tpa_free_edit = {\n\tenable = { is_ai = no }\n" + discounts + "}\n"


def effects() -> str:
    """Call from player_context, where ROOT is the player country."""
    return """tpa_free_on = {
	if = {
		limit = {
			is_ai = no
			tag = ROOT
			NOT = { has_dynamic_modifier = tpa_free_edit }
		}
		add_dynamic_modifier = { modifier = tpa_free_edit days = 1 }
		force_update_dynamic_modifier = yes
	}
}

tpa_free_off = {
	if = {
		limit = {
			is_ai = no
			tag = ROOT
			has_dynamic_modifier = tpa_free_edit
		}
		remove_dynamic_modifier = { modifier = tpa_free_edit }
		force_update_dynamic_modifier = yes
	}
}
"""
