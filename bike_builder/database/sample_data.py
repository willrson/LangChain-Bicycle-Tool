"""Sample component data for testing and development."""

from typing import List, Dict, Any
from ..models.components import ComponentCategory


def get_sample_components() -> List[Dict[str, Any]]:
    """Get sample bike components for testing."""
    
    components = []
    
    # Sample Frames
    components.extend([
        {
            "id": "frame-specialized-tarmac-sl7",
            "name": "Specialized Tarmac SL7",
            "manufacturer": "Specialized",
            "category": ComponentCategory.FRAME.value,
            "specifications": {
                "material": "carbon fiber",
                "geometry": "race",
                "bb_standard": "BSA threaded",
                "headset": "1-1/8 to 1-1/4",
                "seatpost_diameter": "27.2mm",
                "max_tire_width": "32mm"
            },
            "weight": 1050.0,  # grams
            "price": 2500.0,   # USD
            "efficiency_rating": 0.92,
            "power_rating": 0.95,
            "compatibility_ids": ["chainring-shimano-ultegra-compact", "chainring-shimano-ultegra-standard", "derailleur-shimano-ultegra"]
        },
        {
            "id": "frame-trek-emonda-slr",
            "name": "Trek Emonda SLR",
            "manufacturer": "Trek",
            "category": ComponentCategory.FRAME.value,
            "specifications": {
                "material": "carbon fiber",
                "geometry": "climbing",
                "bb_standard": "BB90",
                "headset": "1-1/8 to 1-1/4",
                "seatpost_diameter": "27.2mm",
                "max_tire_width": "28mm"
            },
            "weight": 980.0,
            "price": 3200.0,
            "efficiency_rating": 0.88,
            "power_rating": 0.90,
            "compatibility_ids": ["chainring-sram-red-compact", "chainring-sram-red-standard", "derailleur-sram-red"]
        },
        {
            "id": "frame-canyon-aeroad",
            "name": "Canyon Aeroad CF SLX",
            "manufacturer": "Canyon",
            "category": ComponentCategory.FRAME.value,
            "specifications": {
                "material": "carbon fiber",
                "geometry": "aero",
                "bb_standard": "BB86",
                "headset": "1-1/8 to 1-1/4",
                "seatpost_diameter": "27.2mm",
                "max_tire_width": "30mm"
            },
            "weight": 1150.0,
            "price": 2800.0,
            "efficiency_rating": 0.95,
            "power_rating": 0.88,
            "compatibility_ids": ["chainring-shimano-dura-ace-compact", "chainring-shimano-dura-ace-standard", "derailleur-shimano-dura-ace"]
        }
    ])
    
    # Sample Chainrings - Multiple options per crankset family
    components.extend([
        # Shimano Ultegra Chainring Options
        {
            "id": "chainring-shimano-ultegra-compact",
            "name": "Shimano Ultegra R8000 Compact Chainring",
            "manufacturer": "Shimano",
            "category": ComponentCategory.CHAINRING.value,
            "specifications": {
                "teeth": [50, 34],  # Compact chainring
                "bcd": "110mm",
                "speed": "11-speed",
                "material": "aluminum",
                "type": "compact"
            },
            "weight": 180.0,
            "price": 120.0,
            "efficiency_rating": 0.90,
            "power_rating": 0.88,
            "compatibility_ids": ["chain-shimano-ultegra", "derailleur-shimano-ultegra"]
        },
        {
            "id": "chainring-shimano-ultegra-standard",
            "name": "Shimano Ultegra R8000 Standard Chainring",
            "manufacturer": "Shimano",
            "category": ComponentCategory.CHAINRING.value,
            "specifications": {
                "teeth": [53, 39],  # Standard chainring
                "bcd": "130mm",
                "speed": "11-speed",
                "material": "aluminum",
                "type": "standard"
            },
            "weight": 185.0,
            "price": 130.0,
            "efficiency_rating": 0.91,
            "power_rating": 0.90,
            "compatibility_ids": ["chain-shimano-ultegra", "derailleur-shimano-ultegra"]
        },
        {
            "id": "chainring-shimano-ultegra-sub-compact",
            "name": "Shimano Ultegra R8000 Sub-Compact Chainring",
            "manufacturer": "Shimano",
            "category": ComponentCategory.CHAINRING.value,
            "specifications": {
                "teeth": [48, 32],  # Sub-compact for climbing
                "bcd": "110mm",
                "speed": "11-speed",
                "material": "aluminum",
                "type": "sub-compact"
            },
            "weight": 175.0,
            "price": 125.0,
            "efficiency_rating": 0.89,
            "power_rating": 0.86,
            "compatibility_ids": ["chain-shimano-ultegra", "derailleur-shimano-ultegra"]
        },
        
        # SRAM Red AXS Chainring Options
        {
            "id": "chainring-sram-red-compact",
            "name": "SRAM Red AXS Compact Chainring",
            "manufacturer": "SRAM",
            "category": ComponentCategory.CHAINRING.value,
            "specifications": {
                "teeth": [50, 37],  # SRAM compact
                "bcd": "107mm",
                "speed": "12-speed",
                "material": "aluminum",
                "type": "compact"
            },
            "weight": 165.0,
            "price": 200.0,
            "efficiency_rating": 0.92,
            "power_rating": 0.90,
            "compatibility_ids": ["chain-sram-red", "derailleur-sram-red"]
        },
        {
            "id": "chainring-sram-red-standard",
            "name": "SRAM Red AXS Standard Chainring",
            "manufacturer": "SRAM",
            "category": ComponentCategory.CHAINRING.value,
            "specifications": {
                "teeth": [54, 41],  # SRAM standard
                "bcd": "107mm",
                "speed": "12-speed",
                "material": "aluminum",
                "type": "standard"
            },
            "weight": 170.0,
            "price": 210.0,
            "efficiency_rating": 0.93,
            "power_rating": 0.92,
            "compatibility_ids": ["chain-sram-red", "derailleur-sram-red"]
        },
        {
            "id": "chainring-sram-red-wide",
            "name": "SRAM Red AXS Wide Range Chainring",
            "manufacturer": "SRAM",
            "category": ComponentCategory.CHAINRING.value,
            "specifications": {
                "teeth": [48, 35],  # Wide range for gravel/climbing
                "bcd": "107mm",
                "speed": "12-speed",
                "material": "aluminum",
                "type": "wide-range"
            },
            "weight": 160.0,
            "price": 195.0,
            "efficiency_rating": 0.90,
            "power_rating": 0.88,
            "compatibility_ids": ["chain-sram-red", "derailleur-sram-red"]
        },
        
        # Shimano Dura-Ace Chainring Options
        {
            "id": "chainring-shimano-dura-ace-compact",
            "name": "Shimano Dura-Ace R9100 Compact Chainring",
            "manufacturer": "Shimano",
            "category": ComponentCategory.CHAINRING.value,
            "specifications": {
                "teeth": [50, 34],  # Compact chainring
                "bcd": "110mm",
                "speed": "11-speed",
                "material": "aluminum",
                "type": "compact"
            },
            "weight": 170.0,
            "price": 170.0,
            "efficiency_rating": 0.93,
            "power_rating": 0.90,
            "compatibility_ids": ["chain-shimano-dura-ace", "derailleur-shimano-dura-ace"]
        },
        {
            "id": "chainring-shimano-dura-ace-standard",
            "name": "Shimano Dura-Ace R9100 Standard Chainring",
            "manufacturer": "Shimano",
            "category": ComponentCategory.CHAINRING.value,
            "specifications": {
                "teeth": [53, 39],  # Standard chainring
                "bcd": "130mm",
                "speed": "11-speed",
                "material": "aluminum",
                "type": "standard"
            },
            "weight": 175.0,
            "price": 180.0,
            "efficiency_rating": 0.94,
            "power_rating": 0.92,
            "compatibility_ids": ["chain-shimano-dura-ace", "derailleur-shimano-dura-ace"]
        },
        {
            "id": "chainring-shimano-dura-ace-tt",
            "name": "Shimano Dura-Ace R9100 Time Trial Chainring",
            "manufacturer": "Shimano",
            "category": ComponentCategory.CHAINRING.value,
            "specifications": {
                "teeth": [55, 42],  # Large chainring for TT/track
                "bcd": "130mm",
                "speed": "11-speed",
                "material": "aluminum",
                "type": "time-trial"
            },
            "weight": 180.0,
            "price": 190.0,
            "efficiency_rating": 0.95,
            "power_rating": 0.94,
            "compatibility_ids": ["chain-shimano-dura-ace", "derailleur-shimano-dura-ace"]
        },
        
        # Third-party options
        {
            "id": "chainring-praxis-zayante-compact",
            "name": "Praxis Zayante Carbon Compact Chainring",
            "manufacturer": "Praxis",
            "category": ComponentCategory.CHAINRING.value,
            "specifications": {
                "teeth": [50, 34],  # Compact chainring
                "bcd": "110mm",
                "speed": "11-speed",
                "material": "carbon fiber",
                "type": "compact"
            },
            "weight": 145.0,
            "price": 250.0,
            "efficiency_rating": 0.92,
            "power_rating": 0.89,
            "compatibility_ids": ["chain-shimano-ultegra", "chain-shimano-dura-ace"]
        },
        {
            "id": "chainring-absoluteblack-oval-compact",
            "name": "AbsoluteBLACK Oval Compact Chainring",
            "manufacturer": "AbsoluteBLACK",
            "category": ComponentCategory.CHAINRING.value,
            "specifications": {
                "teeth": [50, 34],  # Compact oval chainring
                "bcd": "110mm",
                "speed": "11-speed",
                "material": "aluminum",
                "type": "compact",
                "shape": "oval"
            },
            "weight": 165.0,
            "price": 180.0,
            "efficiency_rating": 0.93,
            "power_rating": 0.91,
            "compatibility_ids": ["chain-shimano-ultegra", "chain-shimano-dura-ace"]
        }
    ])
    
    # Sample Cassettes
    components.extend([
        {
            "id": "cassette-shimano-ultegra-11-30",
            "name": "Shimano Ultegra R8000 11-30T",
            "manufacturer": "Shimano",
            "category": ComponentCategory.CASSETTE.value,
            "specifications": {
                "teeth_range": "11-30T",
                "speeds": 11,
                "cogs": [11, 12, 13, 14, 15, 17, 19, 21, 24, 27, 30],
                "material": "steel/aluminum"
            },
            "weight": 251.0,
            "price": 85.0,
            "efficiency_rating": 0.88,
            "power_rating": 0.85,
            "compatibility_ids": ["chain-shimano-ultegra", "derailleur-shimano-ultegra"]
        },
        {
            "id": "cassette-sram-red-10-33",
            "name": "SRAM Red AXS 10-33T",
            "manufacturer": "SRAM",
            "category": ComponentCategory.CASSETTE.value,
            "specifications": {
                "teeth_range": "10-33T",
                "speeds": 12,
                "cogs": [10, 11, 12, 13, 14, 15, 17, 19, 21, 24, 28, 33],
                "material": "steel/aluminum"
            },
            "weight": 230.0,
            "price": 150.0,
            "efficiency_rating": 0.90,
            "power_rating": 0.87,
            "compatibility_ids": ["chain-sram-red", "derailleur-sram-red"]
        },
        {
            "id": "cassette-shimano-dura-ace-11-25",
            "name": "Shimano Dura-Ace R9100 11-25T",
            "manufacturer": "Shimano",
            "category": ComponentCategory.CASSETTE.value,
            "specifications": {
                "teeth_range": "11-25T",
                "speeds": 11,
                "cogs": [11, 12, 13, 14, 15, 16, 17, 19, 21, 23, 25],
                "material": "titanium/steel"
            },
            "weight": 215.0,
            "price": 200.0,
            "efficiency_rating": 0.92,
            "power_rating": 0.90,
            "compatibility_ids": ["chain-shimano-dura-ace", "derailleur-shimano-dura-ace"]
        },
        # ZTTO Cassettes - Compatible with both Shimano and SRAM
        {
            "id": "cassette-ztto-11-36",
            "name": "ZTTO 11-36T 11-Speed Cassette",
            "manufacturer": "ZTTO",
            "category": ComponentCategory.CASSETTE.value,
            "specifications": {
                "teeth_range": "11-36T",
                "speeds": 11,
                "cogs": [11, 12, 13, 14, 16, 18, 20, 22, 25, 28, 36],
                "material": "steel/aluminum",
                "compatibility": "Shimano/SRAM 11-speed"
            },
            "weight": 280.0,
            "price": 45.0,
            "efficiency_rating": 0.82,
            "power_rating": 0.80,
            "compatibility_ids": ["chain-shimano-ultegra", "chain-shimano-dura-ace", "derailleur-shimano-ultegra", "derailleur-shimano-dura-ace", "chainring-shimano-ultegra-compact", "chainring-shimano-dura-ace-compact"]
        },
        {
            "id": "cassette-ztto-11-50",
            "name": "ZTTO 11-50T 12-Speed Cassette",
            "manufacturer": "ZTTO",
            "category": ComponentCategory.CASSETTE.value,
            "specifications": {
                "teeth_range": "11-50T",
                "speeds": 12,
                "cogs": [11, 12, 13, 14, 15, 17, 19, 22, 25, 28, 32, 50],
                "material": "steel/aluminum",
                "compatibility": "SRAM 12-speed (works with Shimano chains)"
            },
            "weight": 350.0,
            "price": 65.0,
            "efficiency_rating": 0.80,
            "power_rating": 0.78,
            "compatibility_ids": ["chain-sram-red", "chain-shimano-ultegra", "derailleur-sram-red"]
        },
        {
            "id": "cassette-ztto-10-42",
            "name": "ZTTO 10-42T 11-Speed Wide Range",
            "manufacturer": "ZTTO",
            "category": ComponentCategory.CASSETTE.value,
            "specifications": {
                "teeth_range": "10-42T",
                "speeds": 11,
                "cogs": [10, 11, 12, 13, 14, 16, 18, 21, 24, 28, 42],
                "material": "steel/aluminum",
                "compatibility": "Shimano/SRAM 11-speed"
            },
            "weight": 320.0,
            "price": 55.0,
            "efficiency_rating": 0.81,
            "power_rating": 0.79,
            "compatibility_ids": ["chain-shimano-ultegra", "chain-shimano-dura-ace", "derailleur-shimano-ultegra"]
        }
    ])
    
    # Sample Chains
    components.extend([
        {
            "id": "chain-shimano-ultegra",
            "name": "Shimano Ultegra CN-HG701",
            "manufacturer": "Shimano",
            "category": ComponentCategory.CHAIN.value,
            "specifications": {
                "speeds": 11,
                "length": "116 links",
                "material": "steel",
                "coating": "SIL-TEC"
            },
            "weight": 257.0,
            "price": 35.0,
            "efficiency_rating": 0.85,
            "power_rating": 0.82,
            "compatibility_ids": ["chainring-shimano-ultegra-compact", "chainring-shimano-ultegra-standard", "chainring-shimano-ultegra-sub-compact", "cassette-shimano-ultegra-11-30"]
        },
        {
            "id": "chain-sram-red",
            "name": "SRAM Red AXS Chain",
            "manufacturer": "SRAM",
            "category": ComponentCategory.CHAIN.value,
            "specifications": {
                "speeds": 12,
                "length": "114 links",
                "material": "steel",
                "coating": "hard chrome"
            },
            "weight": 242.0,
            "price": 55.0,
            "efficiency_rating": 0.88,
            "power_rating": 0.85,
            "compatibility_ids": ["chainring-sram-red-compact", "chainring-sram-red-standard", "chainring-sram-red-wide", "cassette-sram-red-10-33"]
        },
        {
            "id": "chain-shimano-dura-ace",
            "name": "Shimano Dura-Ace CN-HG901",
            "manufacturer": "Shimano",
            "category": ComponentCategory.CHAIN.value,
            "specifications": {
                "speeds": 11,
                "length": "116 links",
                "material": "steel",
                "coating": "SIL-TEC"
            },
            "weight": 248.0,
            "price": 45.0,
            "efficiency_rating": 0.90,
            "power_rating": 0.88,
            "compatibility_ids": ["chainring-shimano-dura-ace-compact", "chainring-shimano-dura-ace-standard", "chainring-shimano-dura-ace-tt", "cassette-shimano-dura-ace-11-25"]
        }
    ])
    
    # Sample Derailleurs
    components.extend([
        {
            "id": "derailleur-shimano-ultegra",
            "name": "Shimano Ultegra R8000 Rear Derailleur",
            "manufacturer": "Shimano",
            "category": ComponentCategory.DERAILLEUR.value,
            "specifications": {
                "speeds": 11,
                "max_cog": "32T",
                "cage_length": "medium",
                "material": "carbon/aluminum"
            },
            "weight": 215.0,
            "price": 140.0,
            "efficiency_rating": 0.88,
            "power_rating": 0.85,
            "compatibility_ids": ["cassette-shimano-ultegra-11-30", "chain-shimano-ultegra"]
        },
        {
            "id": "derailleur-sram-red",
            "name": "SRAM Red AXS Rear Derailleur",
            "manufacturer": "SRAM",
            "category": ComponentCategory.DERAILLEUR.value,
            "specifications": {
                "speeds": 12,
                "max_cog": "36T",
                "cage_length": "medium",
                "material": "carbon/aluminum",
                "wireless": True
            },
            "weight": 195.0,
            "price": 350.0,
            "efficiency_rating": 0.92,
            "power_rating": 0.88,
            "compatibility_ids": ["cassette-sram-red-10-33", "chain-sram-red"]
        },
        {
            "id": "derailleur-shimano-dura-ace",
            "name": "Shimano Dura-Ace R9100 Rear Derailleur",
            "manufacturer": "Shimano",
            "category": ComponentCategory.DERAILLEUR.value,
            "specifications": {
                "speeds": 11,
                "max_cog": "30T",
                "cage_length": "short",
                "material": "carbon/aluminum"
            },
            "weight": 185.0,
            "price": 220.0,
            "efficiency_rating": 0.94,
            "power_rating": 0.90,
            "compatibility_ids": ["cassette-shimano-dura-ace-11-25", "chain-shimano-dura-ace"]
        }
    ])
    
    # Sample Wheels
    components.extend([
        {
            "id": "wheels-zipp-303s",
            "name": "Zipp 303S Carbon Clincher",
            "manufacturer": "Zipp",
            "category": ComponentCategory.WHEELS.value,
            "specifications": {
                "rim_depth": "45mm",
                "material": "carbon fiber",
                "brake_type": "rim",
                "hub_type": "standard",
                "spoke_count": "24/28"
            },
            "weight": 1450.0,
            "price": 1200.0,
            "efficiency_rating": 0.90,
            "power_rating": 0.85,
            "compatibility_ids": ["tires-continental-gp5000", "brakes-shimano-ultegra"]
        },
        {
            "id": "wheels-mavic-cosmic-pro",
            "name": "Mavic Cosmic Pro Carbon SL",
            "manufacturer": "Mavic",
            "category": ComponentCategory.WHEELS.value,
            "specifications": {
                "rim_depth": "25mm",
                "material": "carbon fiber",
                "brake_type": "rim",
                "hub_type": "standard",
                "spoke_count": "20/24"
            },
            "weight": 1380.0,
            "price": 800.0,
            "efficiency_rating": 0.85,
            "power_rating": 0.88,
            "compatibility_ids": ["tires-michelin-power", "brakes-sram-red"]
        }
    ])
    
    # Sample Tires
    components.extend([
        {
            "id": "tires-continental-gp5000",
            "name": "Continental Grand Prix 5000",
            "manufacturer": "Continental",
            "category": ComponentCategory.TIRES.value,
            "specifications": {
                "width": "25mm",
                "tpi": "330",
                "compound": "Black Chili",
                "puncture_protection": "Vectran"
            },
            "weight": 230.0,
            "price": 65.0,
            "efficiency_rating": 0.92,
            "power_rating": 0.80,
            "compatibility_ids": ["wheels-zipp-303s", "wheels-mavic-cosmic-pro"]
        },
        {
            "id": "tires-michelin-power",
            "name": "Michelin Power Road",
            "manufacturer": "Michelin",
            "category": ComponentCategory.TIRES.value,
            "specifications": {
                "width": "25mm",
                "tpi": "180",
                "compound": "Bi-Compound",
                "puncture_protection": "Aramid"
            },
            "weight": 240.0,
            "price": 55.0,
            "efficiency_rating": 0.88,
            "power_rating": 0.82,
            "compatibility_ids": ["wheels-zipp-303s", "wheels-mavic-cosmic-pro"]
        }
    ])
    
    # Sample Brakes
    components.extend([
        {
            "id": "brakes-shimano-ultegra",
            "name": "Shimano Ultegra R8000 Brake Calipers",
            "manufacturer": "Shimano",
            "category": ComponentCategory.BRAKES.value,
            "specifications": {
                "type": "rim brake",
                "reach": "49mm",
                "material": "aluminum",
                "pad_type": "cartridge"
            },
            "weight": 320.0,
            "price": 120.0,
            "efficiency_rating": 0.85,
            "power_rating": 0.90,
            "compatibility_ids": ["wheels-zipp-303s", "wheels-mavic-cosmic-pro"]
        },
        {
            "id": "brakes-sram-red",
            "name": "SRAM Red Brake Calipers",
            "manufacturer": "SRAM",
            "category": ComponentCategory.BRAKES.value,
            "specifications": {
                "type": "rim brake",
                "reach": "47mm",
                "material": "aluminum",
                "pad_type": "cartridge"
            },
            "weight": 295.0,
            "price": 150.0,
            "efficiency_rating": 0.88,
            "power_rating": 0.92,
            "compatibility_ids": ["wheels-zipp-303s", "wheels-mavic-cosmic-pro"]
        }
    ])
    
    return components


def get_sample_official_compatibility() -> List[Dict[str, Any]]:
    """Get sample official compatibility data."""
    
    compatibility_data = []
    
    # Shimano Ultegra compatibility
    shimano_ultegra_components = [
        "chainring-shimano-ultegra-compact",
        "chainring-shimano-ultegra-standard", 
        "chainring-shimano-ultegra-sub-compact",
        "cassette-shimano-ultegra-11-30", 
        "chain-shimano-ultegra",
        "derailleur-shimano-ultegra",
        "brakes-shimano-ultegra"
    ]
    
    # Create compatibility matrix for Shimano Ultegra
    for i, comp_a in enumerate(shimano_ultegra_components):
        for comp_b in shimano_ultegra_components[i+1:]:
            compatibility_data.append({
                "component_a_id": comp_a,
                "component_b_id": comp_b,
                "is_compatible": True,
                "notes": "Official Shimano Ultegra compatibility",
                "source": "Shimano official documentation"
            })
    
    # SRAM Red compatibility
    sram_red_components = [
        "chainring-sram-red-compact",
        "chainring-sram-red-standard",
        "chainring-sram-red-wide",
        "cassette-sram-red-10-33",
        "chain-sram-red", 
        "derailleur-sram-red",
        "brakes-sram-red"
    ]
    
    # Create compatibility matrix for SRAM Red
    for i, comp_a in enumerate(sram_red_components):
        for comp_b in sram_red_components[i+1:]:
            compatibility_data.append({
                "component_a_id": comp_a,
                "component_b_id": comp_b,
                "is_compatible": True,
                "notes": "Official SRAM Red AXS compatibility",
                "source": "SRAM official documentation"
            })
    
    # Shimano Dura-Ace compatibility
    shimano_da_components = [
        "chainring-shimano-dura-ace-compact",
        "chainring-shimano-dura-ace-standard",
        "chainring-shimano-dura-ace-tt",
        "cassette-shimano-dura-ace-11-25",
        "chain-shimano-dura-ace",
        "derailleur-shimano-dura-ace"
    ]
    
    # Create compatibility matrix for Shimano Dura-Ace
    for i, comp_a in enumerate(shimano_da_components):
        for comp_b in shimano_da_components[i+1:]:
            compatibility_data.append({
                "component_a_id": comp_a,
                "component_b_id": comp_b,
                "is_compatible": True,
                "notes": "Official Shimano Dura-Ace compatibility",
                "source": "Shimano official documentation"
            })
    
    # Universal wheel/tire compatibility
    wheel_tire_pairs = [
        ("wheels-zipp-303s", "tires-continental-gp5000"),
        ("wheels-zipp-303s", "tires-michelin-power"),
        ("wheels-mavic-cosmic-pro", "tires-continental-gp5000"),
        ("wheels-mavic-cosmic-pro", "tires-michelin-power")
    ]
    
    for wheel, tire in wheel_tire_pairs:
        compatibility_data.append({
            "component_a_id": wheel,
            "component_b_id": tire,
            "is_compatible": True,
            "notes": "Standard 700c wheel/tire compatibility",
            "source": "Industry standard"
        })
    
    # ZTTO Cassette Official Compatibility (as documented by ZTTO)
    ztto_shimano_11_speed_pairs = [
        ("cassette-ztto-11-36", "chain-shimano-ultegra"),
        ("cassette-ztto-11-36", "chain-shimano-dura-ace"),
        ("cassette-ztto-10-42", "chain-shimano-ultegra"),
        ("cassette-ztto-10-42", "chain-shimano-dura-ace"),
        ("cassette-ztto-11-36", "chainring-shimano-ultegra-compact"),
        ("cassette-ztto-10-42", "chainring-shimano-dura-ace-compact")
    ]
    
    for cassette, chain in ztto_shimano_11_speed_pairs:
        compatibility_data.append({
            "component_a_id": cassette,
            "component_b_id": chain,
            "is_compatible": True,
            "notes": "ZTTO official compatibility with Shimano 11-speed chains",
            "source": "ZTTO official documentation"
        })
    
    # ZTTO 12-speed with SRAM
    compatibility_data.append({
        "component_a_id": "cassette-ztto-11-50",
        "component_b_id": "chain-sram-red",
        "is_compatible": True,
        "notes": "ZTTO official compatibility with SRAM 12-speed chains",
        "source": "ZTTO official documentation"
    })
    
    # Third-party chainring compatibility with Shimano chains
    third_party_shimano_compat = [
        ("chainring-praxis-zayante-compact", "chain-shimano-ultegra"),
        ("chainring-praxis-zayante-compact", "chain-shimano-dura-ace"),
        ("chainring-absoluteblack-oval-compact", "chain-shimano-ultegra"),
        ("chainring-absoluteblack-oval-compact", "chain-shimano-dura-ace")
    ]
    
    for chainring, chain in third_party_shimano_compat:
        compatibility_data.append({
            "component_a_id": chainring,
            "component_b_id": chain,
            "is_compatible": True,
            "notes": "Third-party chainring compatible with Shimano chains",
            "source": "Manufacturer specifications"
        })
    
    # Cross-brand incompatibilities
    cross_brand_incompatible = [
        ("chainring-shimano-ultegra-compact", "derailleur-sram-red"),
        ("chainring-sram-red-compact", "derailleur-shimano-ultegra"),
        ("chain-shimano-ultegra", "cassette-sram-red-10-33"),
        ("chain-sram-red", "cassette-shimano-ultegra-11-30")
    ]
    
    for comp_a, comp_b in cross_brand_incompatible:
        compatibility_data.append({
            "component_a_id": comp_a,
            "component_b_id": comp_b,
            "is_compatible": False,
            "notes": "Cross-brand drivetrain incompatibility",
            "source": "Manufacturer specifications"
        })
    
    return compatibility_data


def get_sample_undocumented_compatibility() -> List[Dict[str, Any]]:
    """Get sample undocumented compatibility data from real-world usage."""
    
    return [
        {
            "component_a_id": "chain-shimano-ultegra",
            "component_b_id": "cassette-sram-red-10-33",
            "is_compatible": True,
            "confidence_score": 0.85,
            "notes": "Works well with proper derailleur adjustment. Some users report slightly noisier operation.",
            "reported_by": ["BikeRadar forum", "Reddit r/cycling", "Mechanic reports"]
        },
        {
            "component_a_id": "derailleur-shimano-ultegra",
            "component_b_id": "cassette-sram-red-10-33",
            "is_compatible": False,
            "confidence_score": 0.90,
            "notes": "Shifting performance is poor due to different cable pull ratios. Not recommended.",
            "reported_by": ["Professional mechanics", "Multiple user reports"]
        },
        {
            "component_a_id": "chainring-shimano-dura-ace-standard",
            "component_b_id": "chain-sram-red",
            "is_compatible": True,
            "confidence_score": 0.75,
            "notes": "Functions adequately but may have slightly reduced efficiency. Chain wear may be accelerated.",
            "reported_by": ["Cycling forums", "Amateur mechanic reports"]
        },
        {
            "component_a_id": "brakes-shimano-ultegra",
            "component_b_id": "wheels-mavic-cosmic-pro",
            "is_compatible": True,
            "confidence_score": 0.95,
            "notes": "Excellent compatibility. Brake track width matches perfectly.",
            "reported_by": ["Multiple bike shops", "User reviews", "Professional teams"]
        },
        {
            "component_a_id": "tires-continental-gp5000",
            "component_b_id": "wheels-zipp-303s",
            "is_compatible": True,
            "confidence_score": 0.98,
            "notes": "Perfect fit. Popular combination among racers and enthusiasts.",
            "reported_by": ["Professional teams", "Extensive user feedback", "Bike shop recommendations"]
        },
        # ZTTO Cassette Cross-Brand Compatibility
        {
            "component_a_id": "cassette-ztto-11-36",
            "component_b_id": "chain-shimano-ultegra",
            "is_compatible": True,
            "confidence_score": 0.92,
            "notes": "Excellent compatibility. ZTTO cassettes are designed to work with Shimano chains. Smooth shifting reported.",
            "reported_by": ["Cycling forums", "Bike shop mechanics", "User reviews"]
        },
        {
            "component_a_id": "cassette-ztto-11-36",
            "component_b_id": "derailleur-shimano-ultegra",
            "is_compatible": True,
            "confidence_score": 0.90,
            "notes": "Works well with Shimano derailleurs. May require minor adjustment for optimal shifting.",
            "reported_by": ["Professional mechanics", "User reports", "ZTTO documentation"]
        },
        {
            "component_a_id": "cassette-ztto-11-50",
            "component_b_id": "chain-sram-red",
            "is_compatible": True,
            "confidence_score": 0.95,
            "notes": "Designed for SRAM 12-speed systems. Perfect compatibility with SRAM chains and derailleurs.",
            "reported_by": ["ZTTO specifications", "Professional mechanics", "Gravel cycling community"]
        },
        {
            "component_a_id": "cassette-ztto-11-50",
            "component_b_id": "chain-shimano-ultegra",
            "is_compatible": True,
            "confidence_score": 0.85,
            "notes": "Cross-brand compatibility works but not optimal. Shimano 11-speed chain on 12-speed cassette may have slightly reduced performance.",
            "reported_by": ["Experimental users", "Bike forums", "Mixed drivetrain enthusiasts"]
        },
        {
            "component_a_id": "cassette-ztto-10-42",
            "component_b_id": "derailleur-shimano-ultegra",
            "is_compatible": True,
            "confidence_score": 0.88,
            "notes": "Good compatibility with Shimano derailleurs. The wide range requires proper derailleur capacity but works well.",
            "reported_by": ["Gravel riders", "Bike mechanics", "ZTTO user community"]
        },
        {
            "component_a_id": "cassette-ztto-10-42",
            "component_b_id": "chain-shimano-dura-ace",
            "is_compatible": True,
            "confidence_score": 0.93,
            "notes": "Excellent compatibility. High-end Shimano chains work very well with ZTTO cassettes.",
            "reported_by": ["Performance cyclists", "Bike shop recommendations", "Long-term user reports"]
        },
        # Third-party chainring cross-compatibility
        {
            "component_a_id": "chainring-praxis-zayante-compact",
            "component_b_id": "derailleur-shimano-ultegra",
            "is_compatible": True,
            "confidence_score": 0.88,
            "notes": "Praxis chainrings work well with Shimano derailleurs. Excellent shifting performance reported.",
            "reported_by": ["Cycling enthusiasts", "Bike mechanics", "Product reviews"]
        },
        {
            "component_a_id": "chainring-absoluteblack-oval-compact",
            "component_b_id": "derailleur-shimano-dura-ace",
            "is_compatible": True,
            "confidence_score": 0.90,
            "notes": "AbsoluteBLACK oval chainrings provide smooth power delivery with Shimano systems. Some users report improved efficiency.",
            "reported_by": ["Professional cyclists", "Power meter data", "Long-term testing"]
        },
        {
            "component_a_id": "chainring-shimano-dura-ace-tt",
            "component_b_id": "cassette-shimano-ultegra-11-30",
            "is_compatible": True,
            "confidence_score": 0.85,
            "notes": "Large TT chainrings work with standard cassettes but may require longer cage derailleur for proper chain wrap.",
            "reported_by": ["Time trial specialists", "Bike fitters", "Mechanic recommendations"]
        },
        {
            "component_a_id": "chainring-sram-red-wide",
            "component_b_id": "cassette-ztto-11-50",
            "is_compatible": True,
            "confidence_score": 0.92,
            "notes": "SRAM wide range chainring pairs excellently with ZTTO wide range cassette for gravel and adventure riding.",
            "reported_by": ["Gravel racing community", "Adventure cyclists", "Bike packing forums"]
        }
    ]