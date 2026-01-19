"""
Comprehensive tests for prompt_loader.py
Tests all skill loading, template loading, and edge cases with real files.
"""
import pytest
from pathlib import Path
from core.prompt_loader import (
    load_all_skills_metadata,
    load_skill,
    load_few_shot_examples,
    load_planner_instructions,
    load_aggregator_instructions,
    load_template,
    load_behavior_snippet,
    get_global_system_context,
    BASE_PROMPTS,
)
from core.constants import (
    PLANNER_TEMPLATE_PATH,
    AGGREGATOR_TEMPLATE_PATH,
    EXECUTOR_TEMPLATE_PATH,
)

# All experts in the system
ALL_EXPERTS = [
    "crp_researcher",
    "crp_synthesizer", 
    "crp_critiquer",
    "pdmp_classifier",
    "pdmp_nudger",
    "pdmp_critiquer",
    "rgp_generator",
    "rgp_finalizer",
    "rgp_critiquer",
]


class TestSkillLoading:
    """Tests for skill discovery and loading."""
    
    @pytest.mark.parametrize("expert", ALL_EXPERTS)
    def test_skills_directory_exists(self, expert):
        """Verify skills directory exists for each expert."""
        skills_dir = BASE_PROMPTS / "experts" / expert / "skills"
        assert skills_dir.exists(), f"Skills directory missing for {expert}"
    
    @pytest.mark.parametrize("expert", ALL_EXPERTS)
    def test_load_all_skills_metadata(self, expert):
        """Verify we can load skill metadata for each expert."""
        skills = load_all_skills_metadata(expert)
        assert len(skills) > 0, f"No skills found for {expert}"
        
        for skill in skills:
            assert skill.get("skill_name"), f"Skill missing skill_name for {expert}"
            assert skill.get("when_to_use"), f"Skill missing when_to_use for {expert}"
    
    @pytest.mark.parametrize("expert", ALL_EXPERTS)
    def test_load_each_skill_file(self, expert):
        """Verify each skill file can be loaded individually."""
        skills = load_all_skills_metadata(expert)
        
        for skill in skills:
            skill_name = skill.get("skill_name")
            assert skill_name, f"Skill missing skill_name"
            
            # This should NOT raise FileNotFoundError
            loaded = load_skill(expert, skill_name)
            
            assert loaded.get("skill_name") == skill_name
            assert loaded.get("subskill_prompt"), f"Skill {skill_name} missing subskill_prompt"
    
    def test_load_skill_file_not_found(self):
        """Verify proper error for non-existent skill."""
        with pytest.raises(FileNotFoundError):
            load_skill("crp_researcher", "non_existent_skill")


class TestPlannerInstructions:
    """Tests for planner instructions loading."""
    
    @pytest.mark.parametrize("expert", ALL_EXPERTS)
    def test_planner_instructions_exist(self, expert):
        """Verify planner instructions exist for each expert."""
        instructions = load_planner_instructions(expert)
        assert instructions, f"Missing planner instructions for {expert}"
        assert len(instructions) > 50, f"Planner instructions too short for {expert}"


class TestAggregatorInstructions:
    """Tests for aggregator instructions loading."""
    
    @pytest.mark.parametrize("expert", ALL_EXPERTS)
    def test_aggregator_instructions_file_exists(self, expert):
        """Verify aggregator instructions file exists for each expert."""
        file_path = BASE_PROMPTS / "experts" / expert / "aggregator_instructions.md"
        assert file_path.exists(), f"Missing aggregator_instructions.md for {expert}"


class TestFewShotExamples:
    """Tests for few-shot example loading."""
    
    @pytest.mark.parametrize("expert", ALL_EXPERTS)
    def test_planner_few_shot_exists(self, expert):
        """Verify planner few-shot file exists for each expert."""
        file_path = BASE_PROMPTS / "experts" / expert / "planner_few_shot.md"
        assert file_path.exists(), f"Missing planner_few_shot.md for {expert}"
        
        content = load_few_shot_examples("planner", expert)
        assert content, f"Empty planner few-shot for {expert}"
    
    @pytest.mark.parametrize("expert", ALL_EXPERTS)
    def test_aggregator_few_shot_exists(self, expert):
        """Verify aggregator few-shot file exists for each expert."""
        file_path = BASE_PROMPTS / "experts" / expert / "aggregator_few_shot.md"
        # This is optional - just check it loads without error
        content = load_few_shot_examples("aggregator", expert)
        # May be empty if file doesn't exist, which is OK


class TestTemplates:
    """Tests for template loading."""
    
    def test_planner_template_loads(self):
        """Verify planner template loads and has required placeholders."""
        content = load_template(PLANNER_TEMPLATE_PATH)
        assert content
        assert "{expert}" in content
        assert "{min_subskills}" in content
        assert "{max_subskills}" in content
        assert "{planner_instructions}" in content
        assert "{available_subskills}" in content
        assert "{few_shot_examples}" in content
    
    def test_aggregator_template_loads(self):
        """Verify aggregator template loads and has required placeholders."""
        content = load_template(AGGREGATOR_TEMPLATE_PATH)
        assert content
        assert "{expert}" in content
        assert "{aggregator_instructions}" in content
        assert "{few_shot_examples}" in content
    
    def test_executor_template_loads(self):
        """Verify executor template loads and has required placeholders."""
        content = load_template(EXECUTOR_TEMPLATE_PATH)
        assert content
        assert "{expert}" in content
        assert "{skill_name}" in content
        assert "{subskill_prompt}" in content
        assert "{few_shot_examples}" in content


class TestGlobalSystemContext:
    """Tests for global system context loading."""
    
    def test_global_system_context_loads(self):
        """Verify global system context loads."""
        content = get_global_system_context()
        assert content
        assert len(content) > 1000, "Global system context seems too short"
        assert "DRG" in content or "Digital Resilience" in content



