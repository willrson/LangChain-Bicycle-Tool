"""Compatibility checker tool for bike components."""

from typing import List, Optional, Tuple, Dict, Any
from pydantic import BaseModel, Field

from .base import BaseTool, ToolInput, ToolOutput
from ..database.base import ComponentRepository
from ..config import config


class CompatibilityCheckInput(ToolInput):
    """Input schema for compatibility checking."""
    component_a_id: str = Field(..., description="ID of the first component")
    component_b_id: str = Field(..., description="ID of the second component")


class CompatibilityResult(BaseModel):
    """Individual compatibility result."""
    component_a_id: str = Field(..., description="ID of the first component")
    component_b_id: str = Field(..., description="ID of the second component")
    is_compatible: Optional[bool] = Field(..., description="Whether components are compatible (None if unknown)")
    confidence_score: Optional[float] = Field(..., description="Confidence score 0.0-1.0 (None if unknown)")
    source: str = Field(..., description="Source of compatibility data (official, undocumented, unknown)")
    notes: Optional[str] = Field(None, description="Additional notes about compatibility")


class BatchCompatibilityInput(ToolInput):
    """Input schema for batch compatibility checking."""
    component_pairs: List[Tuple[str, str]] = Field(..., description="List of component ID pairs to check")


class CompatibilityCheckOutput(ToolOutput):
    """Output schema for compatibility checking."""
    result: CompatibilityResult = Field(..., description="Compatibility check result")


class BatchCompatibilityOutput(ToolOutput):
    """Output schema for batch compatibility checking."""
    results: List[CompatibilityResult] = Field(..., description="List of compatibility check results")


class ComponentSearchInput(ToolInput):
    """Input schema for finding compatible components."""
    component_id: str = Field(..., description="ID of the component to find compatibility for")
    target_category: Optional[str] = Field(None, description="Optional category filter for compatible components")
    include_undocumented: bool = Field(True, description="Whether to include undocumented compatibility")
    min_confidence: float = Field(0.0, description="Minimum confidence score for undocumented compatibility", ge=0, le=1)


class CompatibleComponent(BaseModel):
    """Compatible component with compatibility information."""
    component_id: str = Field(..., description="ID of the compatible component")
    component_name: str = Field(..., description="Name of the compatible component")
    manufacturer: str = Field(..., description="Manufacturer of the compatible component")
    category: str = Field(..., description="Category of the compatible component")
    is_compatible: bool = Field(..., description="Whether components are compatible")
    confidence_score: float = Field(..., description="Confidence score 0.0-1.0")
    source: str = Field(..., description="Source of compatibility data")
    notes: Optional[str] = Field(None, description="Additional notes about compatibility")


class ComponentSearchOutput(ToolOutput):
    """Output schema for compatible component search."""
    base_component_id: str = Field(..., description="ID of the base component")
    compatible_components: List[CompatibleComponent] = Field(..., description="List of compatible components")
    total_found: int = Field(..., description="Total number of compatible components found")


class CompatibilityChecker(BaseTool[CompatibilityCheckInput, CompatibilityCheckOutput]):
    """Tool for checking component compatibility using official and undocumented data."""
    
    def __init__(self):
        self.repository = ComponentRepository(config.database)
    
    @property
    def name(self) -> str:
        return "compatibility_checker"
    
    @property
    def description(self) -> str:
        return "Check compatibility between two bike components using official and undocumented compatibility data"
    
    async def execute(self, input_data: CompatibilityCheckInput) -> CompatibilityCheckOutput:
        """
        Check compatibility between two components.
        
        Implements fallback logic:
        1. First check official compatibility database
        2. If no official data found, check undocumented compatibility database
        3. Validate mechanical constraints (e.g., derailleur max sprocket size)
        4. Return unknown if no data found in either source
        """
        await self.repository.initialize()
        
        # Validate that both components exist
        component_a_exists = await self.repository.validate_component_exists(input_data.component_a_id)
        component_b_exists = await self.repository.validate_component_exists(input_data.component_b_id)
        
        if not component_a_exists:
            raise ValueError(f"Component '{input_data.component_a_id}' not found in database")
        if not component_b_exists:
            raise ValueError(f"Component '{input_data.component_b_id}' not found in database")
        
        # Check compatibility using the repository method
        is_compatible, confidence_score, source = await self.repository.check_compatibility(
            input_data.component_a_id, 
            input_data.component_b_id
        )
        
        # Get additional notes if available
        notes = await self._get_compatibility_notes(
            input_data.component_a_id, 
            input_data.component_b_id, 
            source
        )
        
        # Apply mechanical constraint validation 
        # Check constraints for compatible pairs AND unknown pairs (to catch mechanical incompatibilities)
        if is_compatible is True or is_compatible is None:
            constraint_result = await self._validate_mechanical_constraints(
                input_data.component_a_id,
                input_data.component_b_id
            )
            
            if not constraint_result["is_compatible"]:
                is_compatible = False
                confidence_score = 1.0  # High confidence in mechanical constraints
                source = "mechanical_constraint"
                notes = constraint_result["reason"]
        
        result = CompatibilityResult(
            component_a_id=input_data.component_a_id,
            component_b_id=input_data.component_b_id,
            is_compatible=is_compatible,
            confidence_score=confidence_score,
            source=source,
            notes=notes
        )
        
        return CompatibilityCheckOutput(result=result)
    
    async def _get_compatibility_notes(self, component_a_id: str, component_b_id: str, source: str) -> Optional[str]:
        """Get additional notes about compatibility from the database."""
        if source == "official":
            query = """
                SELECT notes 
                FROM official_compatibility 
                WHERE (component_a_id = ? AND component_b_id = ?) 
                   OR (component_a_id = ? AND component_b_id = ?)
            """
        elif source == "undocumented":
            query = """
                SELECT notes 
                FROM undocumented_compatibility 
                WHERE (component_a_id = ? AND component_b_id = ?) 
                   OR (component_a_id = ? AND component_b_id = ?)
            """
        else:
            return None
        
        result = await self.repository.db.fetchone(
            query, 
            (component_a_id, component_b_id, component_b_id, component_a_id)
        )
        
        return result["notes"] if result and result["notes"] else None
    
    async def _validate_mechanical_constraints(self, component_a_id: str, component_b_id: str) -> Dict[str, Any]:
        """
        Validate mechanical constraints between components.
        
        Currently validates:
        - Derailleur max sprocket size vs cassette largest sprocket
        
        Returns:
            Dict with 'is_compatible' (bool) and 'reason' (str) keys
        """
        # Get both components
        component_a = await self.repository.get_component_by_id(component_a_id)
        component_b = await self.repository.get_component_by_id(component_b_id)
        
        if not component_a or not component_b:
            return {"is_compatible": True, "reason": None}
        
        # Check derailleur vs cassette compatibility
        derailleur = None
        cassette = None
        
        if component_a["category"] == "derailleur" and component_b["category"] == "cassette":
            derailleur = component_a
            cassette = component_b
        elif component_a["category"] == "cassette" and component_b["category"] == "derailleur":
            derailleur = component_b
            cassette = component_a
        
        if derailleur and cassette:
            return await self._validate_derailleur_cassette_compatibility(derailleur, cassette)
        
        # No mechanical constraints to validate for this component pair
        return {"is_compatible": True, "reason": None}
    
    async def _validate_derailleur_cassette_compatibility(self, derailleur: Dict[str, Any], cassette: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate that a derailleur can handle the cassette's largest sprocket.
        
        Uses both official and unofficial (real-world) capacity limits:
        - Official max_cog: Manufacturer specified limit
        - Unofficial max_cog: Official limit + 4T (real-world compatibility)
        
        Args:
            derailleur: Derailleur component data
            cassette: Cassette component data
            
        Returns:
            Dict with 'is_compatible' (bool) and 'reason' (str) keys
        """
        # Get derailleur max cog capacity
        derailleur_specs = derailleur.get("specifications", {})
        max_cog_str = derailleur_specs.get("max_cog")
        
        if not max_cog_str:
            # No max cog specified, assume compatible
            return {"is_compatible": True, "reason": None}
        
        # Parse max cog (e.g., "32T" -> 32)
        try:
            official_max_cog = int(max_cog_str.rstrip("T"))
        except (ValueError, AttributeError):
            # Can't parse max cog, assume compatible
            return {"is_compatible": True, "reason": None}
        
        # Calculate unofficial max sprocket size (official + 4T)
        unofficial_max_cog = official_max_cog + 4
        
        # Get cassette largest sprocket
        cassette_specs = cassette.get("specifications", {})
        largest_sprocket = self._get_largest_sprocket(cassette_specs)
        
        if largest_sprocket is None:
            # Can't determine largest sprocket, assume compatible
            return {"is_compatible": True, "reason": None}
        
        # Check compatibility levels
        if largest_sprocket <= official_max_cog:
            # Within official capacity - fully compatible
            return {"is_compatible": True, "reason": None}
        elif largest_sprocket <= unofficial_max_cog:
            # Within unofficial capacity - compatible but with caveats
            reason = (
                f"Derailleur {derailleur['name']} officially supports up to {official_max_cog}T, "
                f"but can handle {largest_sprocket}T cassette with potential performance compromises. "
                f"Unofficial compatibility based on real-world usage."
            )
            return {"is_compatible": True, "reason": reason}
        else:
            # Exceeds even unofficial capacity - incompatible
            reason = (
                f"Derailleur {derailleur['name']} has max capacity of {official_max_cog}T "
                f"(unofficial limit {unofficial_max_cog}T), but cassette {cassette['name']} "
                f"has {largest_sprocket}T largest sprocket"
            )
            return {"is_compatible": False, "reason": reason}
    
    def _get_largest_sprocket(self, cassette_specs: Dict[str, Any]) -> Optional[int]:
        """
        Extract the largest sprocket size from cassette specifications.
        
        Tries multiple methods:
        1. Parse from 'cogs' array (most reliable)
        2. Parse from 'teeth_range' string (e.g., "11-36T")
        
        Args:
            cassette_specs: Cassette specifications dictionary
            
        Returns:
            Largest sprocket size in teeth, or None if can't determine
        """
        # Method 1: Use cogs array if available
        cogs = cassette_specs.get("cogs")
        if cogs and isinstance(cogs, list) and len(cogs) > 0:
            try:
                return max(int(cog) for cog in cogs)
            except (ValueError, TypeError):
                pass
        
        # Method 2: Parse from teeth_range string
        teeth_range = cassette_specs.get("teeth_range")
        if teeth_range and isinstance(teeth_range, str):
            try:
                # Extract the second number from patterns like "11-36T"
                parts = teeth_range.replace("T", "").split("-")
                if len(parts) == 2:
                    return int(parts[1])
            except (ValueError, IndexError):
                pass
        
        return None
    
    def validate_input(self, input_data: Dict[str, Any]) -> CompatibilityCheckInput:
        """Validate and parse input data."""
        return CompatibilityCheckInput(**input_data)


class BatchCompatibilityChecker(BaseTool[BatchCompatibilityInput, BatchCompatibilityOutput]):
    """Tool for checking compatibility of multiple component pairs."""
    
    def __init__(self):
        self.repository = ComponentRepository(config.database)
        self.single_checker = CompatibilityChecker()
    
    @property
    def name(self) -> str:
        return "batch_compatibility_checker"
    
    @property
    def description(self) -> str:
        return "Check compatibility for multiple component pairs in a single operation"
    
    async def execute(self, input_data: BatchCompatibilityInput) -> BatchCompatibilityOutput:
        """Check compatibility for multiple component pairs."""
        await self.repository.initialize()
        
        results = []
        for component_a_id, component_b_id in input_data.component_pairs:
            try:
                check_input = CompatibilityCheckInput(
                    component_a_id=component_a_id,
                    component_b_id=component_b_id
                )
                check_output = await self.single_checker.execute(check_input)
                results.append(check_output.result)
            except Exception as e:
                # Create an error result for failed checks
                error_result = CompatibilityResult(
                    component_a_id=component_a_id,
                    component_b_id=component_b_id,
                    is_compatible=None,
                    confidence_score=None,
                    source="error",
                    notes=f"Error checking compatibility: {str(e)}"
                )
                results.append(error_result)
        
        return BatchCompatibilityOutput(results=results)
    
    def validate_input(self, input_data: Dict[str, Any]) -> BatchCompatibilityInput:
        """Validate and parse input data."""
        return BatchCompatibilityInput(**input_data)


class CompatibleComponentFinder(BaseTool[ComponentSearchInput, ComponentSearchOutput]):
    """Tool for finding all components compatible with a given component."""
    
    def __init__(self):
        self.repository = ComponentRepository(config.database)
    
    @property
    def name(self) -> str:
        return "compatible_component_finder"
    
    @property
    def description(self) -> str:
        return "Find all components compatible with a given component, with optional category filtering"
    
    async def execute(self, input_data: ComponentSearchInput) -> ComponentSearchOutput:
        """Find all compatible components for the given component."""
        await self.repository.initialize()
        
        # Validate that the base component exists
        component_exists = await self.repository.validate_component_exists(input_data.component_id)
        if not component_exists:
            raise ValueError(f"Component '{input_data.component_id}' not found in database")
        
        compatible_components = []
        
        # Get officially compatible components
        official_query = """
            SELECT c.id, c.name, c.manufacturer, c.category, 
                   oc.is_compatible, 1.0 as confidence_score, 'official' as source, oc.notes
            FROM components c
            JOIN official_compatibility oc ON 
                (oc.component_a_id = ? AND oc.component_b_id = c.id) OR
                (oc.component_b_id = ? AND oc.component_a_id = c.id)
            WHERE oc.is_compatible = true
        """
        
        params = [input_data.component_id, input_data.component_id]
        
        if input_data.target_category:
            official_query += " AND c.category = ?"
            params.append(input_data.target_category)
        
        official_results = await self.repository.db.fetchall(official_query, tuple(params))
        
        for row in official_results:
            compatible_components.append(CompatibleComponent(
                component_id=row["id"],
                component_name=row["name"],
                manufacturer=row["manufacturer"],
                category=row["category"],
                is_compatible=row["is_compatible"],
                confidence_score=row["confidence_score"],
                source=row["source"],
                notes=row["notes"]
            ))
        
        # Get undocumented compatible components if requested
        if input_data.include_undocumented:
            undoc_query = """
                SELECT c.id, c.name, c.manufacturer, c.category, 
                       uc.is_compatible, uc.confidence_score, 'undocumented' as source, uc.notes
                FROM components c
                JOIN undocumented_compatibility uc ON 
                    (uc.component_a_id = ? AND uc.component_b_id = c.id) OR
                    (uc.component_b_id = ? AND uc.component_a_id = c.id)
                WHERE uc.is_compatible = true AND uc.confidence_score >= ?
            """
            
            params = [input_data.component_id, input_data.component_id, input_data.min_confidence]
            
            if input_data.target_category:
                undoc_query += " AND c.category = ?"
                params.append(input_data.target_category)
            
            undoc_results = await self.repository.db.fetchall(undoc_query, tuple(params))
            
            for row in undoc_results:
                # Avoid duplicates (component might be in both official and undocumented)
                if not any(comp.component_id == row["id"] for comp in compatible_components):
                    compatible_components.append(CompatibleComponent(
                        component_id=row["id"],
                        component_name=row["name"],
                        manufacturer=row["manufacturer"],
                        category=row["category"],
                        is_compatible=row["is_compatible"],
                        confidence_score=row["confidence_score"],
                        source=row["source"],
                        notes=row["notes"]
                    ))
        
        # Apply mechanical constraint validation to filter out incompatible components
        validated_components = []
        for comp in compatible_components:
            # Check mechanical constraints
            constraint_result = await self._validate_mechanical_constraints(
                input_data.component_id,
                comp.component_id
            )
            
            if constraint_result["is_compatible"]:
                validated_components.append(comp)
            else:
                # Create a new component entry with constraint failure info
                constrained_comp = CompatibleComponent(
                    component_id=comp.component_id,
                    component_name=comp.component_name,
                    manufacturer=comp.manufacturer,
                    category=comp.category,
                    is_compatible=False,
                    confidence_score=1.0,  # High confidence in mechanical constraints
                    source="mechanical_constraint",
                    notes=constraint_result["reason"]
                )
                # Only include constraint failures if user wants to see why things don't work
                # For now, we'll just exclude them from results
        
        # Sort by confidence score (descending) and then by name
        validated_components.sort(key=lambda x: (-x.confidence_score, x.component_name))
        
        return ComponentSearchOutput(
            base_component_id=input_data.component_id,
            compatible_components=validated_components,
            total_found=len(validated_components)
        )
    
    async def _validate_mechanical_constraints(self, component_a_id: str, component_b_id: str) -> Dict[str, Any]:
        """
        Validate mechanical constraints between components.
        
        Currently validates:
        - Derailleur max sprocket size vs cassette largest sprocket
        
        Returns:
            Dict with 'is_compatible' (bool) and 'reason' (str) keys
        """
        # Get both components
        component_a = await self.repository.get_component_by_id(component_a_id)
        component_b = await self.repository.get_component_by_id(component_b_id)
        
        if not component_a or not component_b:
            return {"is_compatible": True, "reason": None}
        
        # Check derailleur vs cassette compatibility
        derailleur = None
        cassette = None
        
        if component_a["category"] == "derailleur" and component_b["category"] == "cassette":
            derailleur = component_a
            cassette = component_b
        elif component_a["category"] == "cassette" and component_b["category"] == "derailleur":
            derailleur = component_b
            cassette = component_a
        
        if derailleur and cassette:
            return await self._validate_derailleur_cassette_compatibility(derailleur, cassette)
        
        # No mechanical constraints to validate for this component pair
        return {"is_compatible": True, "reason": None}
    
    async def _validate_derailleur_cassette_compatibility(self, derailleur: Dict[str, Any], cassette: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate that a derailleur can handle the cassette's largest sprocket.
        
        Uses both official and unofficial (real-world) capacity limits:
        - Official max_cog: Manufacturer specified limit
        - Unofficial max_cog: Official limit + 4T (real-world compatibility)
        
        Args:
            derailleur: Derailleur component data
            cassette: Cassette component data
            
        Returns:
            Dict with 'is_compatible' (bool) and 'reason' (str) keys
        """
        # Get derailleur max cog capacity
        derailleur_specs = derailleur.get("specifications", {})
        max_cog_str = derailleur_specs.get("max_cog")
        
        if not max_cog_str:
            # No max cog specified, assume compatible
            return {"is_compatible": True, "reason": None}
        
        # Parse max cog (e.g., "32T" -> 32)
        try:
            official_max_cog = int(max_cog_str.rstrip("T"))
        except (ValueError, AttributeError):
            # Can't parse max cog, assume compatible
            return {"is_compatible": True, "reason": None}
        
        # Calculate unofficial max sprocket size (official + 4T)
        unofficial_max_cog = official_max_cog + 4
        
        # Get cassette largest sprocket
        cassette_specs = cassette.get("specifications", {})
        largest_sprocket = self._get_largest_sprocket(cassette_specs)
        
        if largest_sprocket is None:
            # Can't determine largest sprocket, assume compatible
            return {"is_compatible": True, "reason": None}
        
        # Check compatibility levels
        if largest_sprocket <= official_max_cog:
            # Within official capacity - fully compatible
            return {"is_compatible": True, "reason": None}
        elif largest_sprocket <= unofficial_max_cog:
            # Within unofficial capacity - compatible but with caveats
            reason = (
                f"Derailleur {derailleur['name']} officially supports up to {official_max_cog}T, "
                f"but can handle {largest_sprocket}T cassette with potential performance compromises. "
                f"Unofficial compatibility based on real-world usage."
            )
            return {"is_compatible": True, "reason": reason}
        else:
            # Exceeds even unofficial capacity - incompatible
            reason = (
                f"Derailleur {derailleur['name']} has max capacity of {official_max_cog}T "
                f"(unofficial limit {unofficial_max_cog}T), but cassette {cassette['name']} "
                f"has {largest_sprocket}T largest sprocket"
            )
            return {"is_compatible": False, "reason": reason}
    
    def _get_largest_sprocket(self, cassette_specs: Dict[str, Any]) -> Optional[int]:
        """
        Extract the largest sprocket size from cassette specifications.
        
        Tries multiple methods:
        1. Parse from 'cogs' array (most reliable)
        2. Parse from 'teeth_range' string (e.g., "11-36T")
        
        Args:
            cassette_specs: Cassette specifications dictionary
            
        Returns:
            Largest sprocket size in teeth, or None if can't determine
        """
        # Method 1: Use cogs array if available
        cogs = cassette_specs.get("cogs")
        if cogs and isinstance(cogs, list) and len(cogs) > 0:
            try:
                return max(int(cog) for cog in cogs)
            except (ValueError, TypeError):
                pass
        
        # Method 2: Parse from teeth_range string
        teeth_range = cassette_specs.get("teeth_range")
        if teeth_range and isinstance(teeth_range, str):
            try:
                # Extract the second number from patterns like "11-36T"
                parts = teeth_range.replace("T", "").split("-")
                if len(parts) == 2:
                    return int(parts[1])
            except (ValueError, IndexError):
                pass
        
        return None
    
    def validate_input(self, input_data: Dict[str, Any]) -> ComponentSearchInput:
        """Validate and parse input data."""
        return ComponentSearchInput(**input_data)


class AlternativeComponentSuggester(BaseTool[CompatibilityCheckInput, ComponentSearchOutput]):
    """Tool for suggesting alternative components when compatibility fails."""
    
    def __init__(self):
        self.repository = ComponentRepository(config.database)
        self.finder = CompatibleComponentFinder()
    
    @property
    def name(self) -> str:
        return "alternative_component_suggester"
    
    @property
    def description(self) -> str:
        return "Suggest alternative components when two components are incompatible"
    
    async def execute(self, input_data: CompatibilityCheckInput) -> ComponentSearchOutput:
        """
        Suggest alternative components when compatibility fails.
        
        Strategy:
        1. Check if the components are actually incompatible
        2. If incompatible, find alternatives for component_b that are compatible with component_a
        3. Return suggestions from the same category as component_b
        """
        await self.repository.initialize()
        
        # First check if components are actually incompatible
        checker = CompatibilityChecker()
        compatibility_result = await checker.execute(input_data)
        
        if compatibility_result.result.is_compatible is True:
            # Components are compatible, no alternatives needed
            return ComponentSearchOutput(
                base_component_id=input_data.component_a_id,
                compatible_components=[],
                total_found=0
            )
        
        # Get the category of component_b to find alternatives in the same category
        component_b = await self.repository.get_component_by_id(input_data.component_b_id)
        if not component_b:
            raise ValueError(f"Component '{input_data.component_b_id}' not found in database")
        
        # Find compatible alternatives in the same category as component_b
        search_input = ComponentSearchInput(
            component_id=input_data.component_a_id,
            target_category=component_b["category"],
            include_undocumented=True,
            min_confidence=0.7  # Only suggest high-confidence alternatives
        )
        
        alternatives = await self.finder.execute(search_input)
        
        # Filter out the original component_b from suggestions
        filtered_alternatives = [
            comp for comp in alternatives.compatible_components 
            if comp.component_id != input_data.component_b_id
        ]
        
        return ComponentSearchOutput(
            base_component_id=input_data.component_a_id,
            compatible_components=filtered_alternatives,
            total_found=len(filtered_alternatives)
        )
    
    def validate_input(self, input_data: Dict[str, Any]) -> CompatibilityCheckInput:
        """Validate and parse input data."""
        return CompatibilityCheckInput(**input_data)