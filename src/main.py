"""Main orchestration script for Asana seed data generation."""
import os
import sqlite3
from datetime import datetime
import asyncio
from dotenv import load_dotenv
from pathlib import Path

from src.generators.users import OrganizationGenerator, UserGenerator
from src.generators.projects import TeamGenerator, ProjectGenerator
from src.generators.tasks import (
    TaskGenerator, CommentGenerator, CustomFieldGenerator,
    TagGenerator, AttachmentGenerator
)
from src.utils.date_helper import DateHelper
from src.utils.llm_helper import LLMHelper
from src.models import (
    Organization, User, Team, TeamMembership, Project, Section, Task
)

load_dotenv()

class AsanaSimulationGenerator:
    """Main class to orchestrate Asana simulation data generation."""
    
    def __init__(self):
        self.db_path = os.getenv('DB_PATH', 'output/asana_simulation.sqlite')
        self.org_size = int(os.getenv('ORG_SIZE', 7500))
        self.num_teams = int(os.getenv('NUM_TEAMS', 50))
        self.num_projects = int(os.getenv('NUM_PROJECTS', 200))
        
        start_date = os.getenv('START_DATE', '2024-08-01')
        end_date = os.getenv('END_DATE', '2025-01-31')
        
        self.date_helper = DateHelper(start_date, end_date)
        self.llm_helper = LLMHelper(model='llama-3.3-70b-versatile')
        
        # Ensure output directory exists
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
    
    def init_database(self):
        """Initialize database with schema."""
        print(f"Initializing database: {self.db_path}")
        
        # Remove existing database
        if os.path.exists(self.db_path):
            os.remove(self.db_path)
        
        conn = sqlite3.connect(self.db_path)
        
        # Load and execute schema
        with open('schema.sql', 'r') as f:
            schema_sql = f.read()
            conn.executescript(schema_sql)
        
        conn.commit()
        return conn

    def _connect_existing_db(self):
        """Connect to existing DB without reinitializing schema."""
        if not os.path.exists(self.db_path):
            raise FileNotFoundError(f"Database not found at {self.db_path}; cannot resume.")
        return sqlite3.connect(self.db_path)

    def _load_state(self, conn: sqlite3.Connection):
        """Load existing entities from DB into model objects for resuming."""
        cursor = conn.cursor()

        # Organization (single)
        cursor.execute("SELECT org_id, name, domain, is_organization, created_at, num_employees FROM organizations LIMIT 1")
        row = cursor.fetchone()
        org = None
        if row:
            org = Organization(
                org_id=row[0], name=row[1], domain=row[2], is_organization=bool(row[3]),
                created_at=datetime.fromisoformat(row[4]) if row[4] else None,
                num_employees=row[5]
            )

        # Users
        cursor.execute("SELECT user_id, org_id, email, name, role, department, photo_url, created_at, is_active FROM users")
        users = []
        for r in cursor.fetchall():
            users.append(User(
                user_id=r[0], org_id=r[1], email=r[2], name=r[3], role=r[4],
                department=r[5], photo_url=r[6], created_at=datetime.fromisoformat(r[7]) if r[7] else None,
                is_active=bool(r[8])
            ))

        # Teams
        cursor.execute("SELECT team_id, org_id, name, description, team_type, created_at FROM teams")
        teams = []
        for r in cursor.fetchall():
            teams.append(Team(
                team_id=r[0], org_id=r[1], name=r[2], description=r[3], team_type=r[4],
                created_at=datetime.fromisoformat(r[5]) if r[5] else None
            ))

        # Memberships
        cursor.execute("SELECT membership_id, team_id, user_id, role, joined_at FROM team_memberships")
        memberships = []
        for r in cursor.fetchall():
            memberships.append(TeamMembership(
                membership_id=r[0], team_id=r[1], user_id=r[2], role=r[3],
                joined_at=datetime.fromisoformat(r[4]) if r[4] else None
            ))

        # Projects
        cursor.execute("SELECT project_id, team_id, name, description, project_type, owner_id, status, privacy, created_at, due_date, archived, color FROM projects")
        projects = []
        for r in cursor.fetchall():
            projects.append(Project(
                project_id=r[0], team_id=r[1], name=r[2], description=r[3], project_type=r[4],
                owner_id=r[5], status=r[6], privacy=r[7],
                created_at=datetime.fromisoformat(r[8]) if r[8] else None,
                due_date=datetime.fromisoformat(r[9]).date() if r[9] else None,
                archived=bool(r[10]), color=r[11]
            ))

        # Sections
        cursor.execute("SELECT section_id, project_id, name, position, created_at FROM sections")
        sections = []
        for r in cursor.fetchall():
            sections.append(Section(
                section_id=r[0], project_id=r[1], name=r[2], position=r[3],
                created_at=datetime.fromisoformat(r[4]) if r[4] else None
            ))

        # Tasks
        cursor.execute("SELECT task_id, project_id, section_id, parent_task_id, name, description, assignee_id, created_by, created_at, modified_at, due_date, start_date, completed, completed_at, completed_by, priority, num_hearts, num_subtasks, num_subtasks_completed FROM tasks")
        tasks = []
        for r in cursor.fetchall():
            tasks.append(Task(
                task_id=r[0], project_id=r[1], section_id=r[2], parent_task_id=r[3], name=r[4],
                description=r[5], assignee_id=r[6], created_by=r[7],
                created_at=datetime.fromisoformat(r[8]) if r[8] else None,
                modified_at=datetime.fromisoformat(r[9]) if r[9] else None,
                due_date=datetime.fromisoformat(r[10]).date() if r[10] else None,
                start_date=datetime.fromisoformat(r[11]).date() if r[11] else None,
                completed=bool(r[12]),
                completed_at=datetime.fromisoformat(r[13]) if r[13] else None,
                completed_by=r[14], priority=r[15], num_hearts=r[16], num_subtasks=r[17], num_subtasks_completed=r[18]
            ))

        return {
            'org': org,
            'users': users,
            'teams': teams,
            'memberships': memberships,
            'projects': projects,
            'sections': sections,
            'tasks': tasks
        }
    
    async def generate(self):
        """Generate all data."""
        print("=" * 60)
        print("ASANA SIMULATION DATA GENERATION")
        print("=" * 60)
        print(f"Organization size: {self.org_size} employees")
        print(f"Number of teams: {self.num_teams}")
        print(f"Number of projects: {self.num_projects}")
        print("=" * 60)
        
        # Determine start step
        start_step = int(os.getenv('START_STEP', '1'))
        only_step_env = os.getenv('ONLY_STEP')
        only_step = int(only_step_env) if only_step_env and only_step_env.isdigit() else None

        # If ONLY_STEP is provided, we'll treat start_step as that step and
        # exit immediately after completing it.
        if only_step is not None:
            start_step = only_step

        # Initialize or connect to existing database depending on resume step
        if start_step <= 1:
            conn = self.init_database()
            state = None
        else:
            try:
                conn = self._connect_existing_db()
            except FileNotFoundError as e:
                print(f"Error: {e}")
                return
            state = self._load_state(conn)
        
        # Step 1: Generate Organization
        if start_step <= 1:
            print("\n[1/9] Generating organization...")
            org_gen = OrganizationGenerator(self.date_helper)
            org = org_gen.generate(self.org_size)
            org_gen.save_to_db(conn, org)
            print(f"  ✓ Created organization: {org.name}")
        else:
            org = state['org']
            print("\n[1/9] Skipping organization generation (resuming).")

        if only_step == 1:
            print(f"Only step {only_step} requested — exiting.")
            conn.close()
            return
        
        # Step 2: Generate Users
        if start_step <= 2:
            print(f"\n[2/9] Generating {self.org_size} users...")
            user_gen = UserGenerator(self.date_helper)
            users = user_gen.generate_users(org, self.org_size)
            user_gen.save_to_db(conn, users)
            print(f"  ✓ Created {len(users)} users")
        else:
            users = state['users']
            print("\n[2/9] Skipping users generation (resuming).")

        if only_step == 2:
            print(f"Only step {only_step} requested — exiting.")
            conn.close()
            return
        
        # Step 3: Generate Teams
        if start_step <= 3:
            print(f"\n[3/9] Generating {self.num_teams} teams...")
            team_gen = TeamGenerator(self.date_helper)
            teams, memberships = team_gen.generate_teams(org.org_id, self.num_teams, users)
            team_gen.save_to_db(conn, teams, memberships)
            print(f"  ✓ Created {len(teams)} teams with {len(memberships)} memberships")
        else:
            teams = state['teams']
            memberships = state['memberships']
            print("\n[3/9] Skipping teams generation (resuming).")

        if only_step == 3:
            print(f"Only step {only_step} requested — exiting.")
            conn.close()
            return
        
        # Step 4: Generate Projects
        if start_step <= 4:
            print(f"\n[4/9] Generating {self.num_projects} projects...")
            project_gen = ProjectGenerator(self.date_helper, self.llm_helper)
            projects, sections = await project_gen.generate_projects(teams, users, self.num_projects)
            project_gen.save_to_db(conn, projects, sections)
            print(f"  ✓ Created {len(projects)} projects with {len(sections)} sections")
        else:
            projects = state['projects']
            sections = state['sections']
            print("\n[4/9] Skipping projects generation (resuming).")

        if only_step == 4:
            print(f"Only step {only_step} requested — exiting.")
            conn.close()
            return
        
        # Step 5: Generate Tasks
        if start_step <= 5:
            print(f"\n[5/9] Generating tasks (20-100 per project)...")
            task_gen = TaskGenerator(self.date_helper, self.llm_helper)
            tasks = await task_gen.generate_tasks(projects, sections, users, memberships, num_tasks_range=(20, 100))
            task_gen.save_to_db(conn, tasks)
            print(f"  ✓ Created {len(tasks)} tasks")
        else:
            tasks = state['tasks']
            print("\n[5/9] Skipping tasks generation (resuming).")

        if only_step == 5:
            # We have the tasks loaded from DB, but user requested to run only step 5.
            # If start_step <=5 we would have generated tasks; here we exit after step 5.
            print(f"Only step {only_step} requested — exiting.")
            conn.close()
            return
        
        # Step 6: Generate Comments
        if start_step <= 6:
            print(f"\n[6/9] Generating comments...")
            comment_gen = CommentGenerator(self.date_helper, self.llm_helper)
            comments = await comment_gen.generate_comments(tasks, users)
            comment_gen.save_to_db(conn, comments)
            print(f"  ✓ Created {len(comments)} comments")
        else:
            # Load comments if they exist
            cursor = conn.cursor()
            cursor.execute("SELECT comment_id, task_id, user_id, text, comment_type, created_at FROM comments")
            comments = [ ]
            for r in cursor.fetchall():
                comments.append(r)
            print("\n[6/9] Skipping comments generation (resuming).")

        if only_step == 6:
            print(f"Only step {only_step} requested — exiting.")
            conn.close()
            return
        
        # Step 7: Generate Custom Fields
        print(f"\n[7/9] Generating custom fields...")
        custom_field_gen = CustomFieldGenerator(self.date_helper)
        field_defs, field_values = custom_field_gen.generate_custom_fields(projects, tasks)
        custom_field_gen.save_to_db(conn, field_defs, field_values)
        print(f"  ✓ Created {len(field_defs)} custom field definitions with {len(field_values)} values")
        
        # Step 8: Generate Tags
        print(f"\n[8/9] Generating tags...")
        tag_gen = TagGenerator(self.date_helper)
        tags, task_tags = tag_gen.generate_tags(org.org_id, tasks)
        tag_gen.save_to_db(conn, tags, task_tags)
        print(f"  ✓ Created {len(tags)} tags with {len(task_tags)} task associations")
        
        # Step 9: Generate Attachments
        print(f"\n[9/9] Generating attachments...")
        attachment_gen = AttachmentGenerator(self.date_helper)
        attachments = attachment_gen.generate_attachments(tasks, users)
        attachment_gen.save_to_db(conn, attachments)
        print(f"  ✓ Created {len(attachments)} attachment records")
        
        # Step 7,8,9 continue as before

        # Close connection
        conn.close()
        
        print("\n" + "=" * 60)
        print("GENERATION COMPLETE!")
        print("=" * 60)
        print(f"Database saved to: {self.db_path}")
        print(f"Total records:")
        print(f"  - Organizations: 1")
        print(f"  - Users: {len(users)}")
        print(f"  - Teams: {len(teams)}")
        print(f"  - Team Memberships: {len(memberships)}")
        print(f"  - Projects: {len(projects)}")
        print(f"  - Sections: {len(sections)}")
        print(f"  - Tasks: {len(tasks)}")
        print(f"  - Comments: {len(comments)}")
        print(f"  - Custom Fields: {len(field_defs)} definitions, {len(field_values)} values")
        print(f"  - Tags: {len(tags)} tags, {len(task_tags)} associations")
        print(f"  - Attachments: {len(attachments)}")
        print("=" * 60)

async def main():
    """Entry point."""
    generator = AsanaSimulationGenerator()
    await generator.generate()

if __name__ == '__main__':
    asyncio.run(main())
