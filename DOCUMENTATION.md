# 🧩 Asana Simulation – Complete Documentation

This document provides **comprehensive technical documentation** for the **Asana seed data simulation**, covering database design, entity relationships, data generation logic, and research-backed assumptions.

The system is designed to simulate an **enterprise-scale B2B SaaS workspace (5,000–10,000 users)** and is suitable for **reinforcement learning (RL), analytics, system testing, and benchmarking**.

---

## 📑 Table of Contents

1. [Overview](#overview)
2. [Database Schema](#database-schema)
3. [Entity–Relationship Diagram](#entity–relationship-diagram)
4. [Seed Data Methodology](#seed-data-methodology)
5. [Data Sources and Research](#data-sources-and-research)
6. [Consistency Guarantees](#consistency-guarantees)
7. [Conclusion](#conclusion)

---

## Overview

The Asana simulation replicates a realistic enterprise workspace by modeling:

- Organizational structure (organizations, teams, users)
- Work management (projects, sections, tasks, subtasks)
- Collaboration (comments, attachments, tags)
- Customization (custom fields and values)

All data is **synthetically generated but statistically grounded** using real-world research, industry benchmarks, and Asana usage patterns.

---

## Database Schema

### Design Principles

- **Enterprise realism** – mirrors real Asana usage in large SaaS companies
- **Scalability** – supports tens of thousands of users and millions of records
- **Relational integrity** – strict foreign key enforcement
- **Temporal realism** – all timestamps follow business-hour patterns
- **RL suitability** – avoids shortcuts or unrealistic correlations

---

### Key Design Decisions

#### 1. Custom Fields (EAV Pattern)

**Tables**:
- `custom_field_definitions`
- `custom_field_values`

**Rationale**:
- Projects define their own schemas
- Supports enums, numbers, text, and dates
- Enables flexible project-specific metadata

---

#### 2. Task Hierarchy

**Approach**: Self-referencing `parent_task_id`

- `NULL` → parent task
- Non-NULL → subtask

**Benefits**:
- Unlimited nesting
- No separate subtasks table
- Matches Asana’s internal model

---

#### 3. UUID-Based Identifiers

**Why UUIDs?**

- Matches Asana GID format
- Prevents enumeration attacks
- Enables distributed generation
- Ideal for RL environments

---

## Entity–Relationship Diagram

```
organizations
   ├── users
   ├── teams
   │     ├── team_memberships ── users
   │     └── projects
   │           ├── sections
   │           ├── tasks
   │           │     ├── comments
   │           │     ├── attachments
   │           │     ├── custom_field_values
   │           │     └── task_tags ── tags
   │           └── custom_field_definitions
   └── tags
```

### Relationship Summary

| Relationship | Type |
|--------------|------|
| Organization → Users | 1:N |
| Organization → Teams | 1:N |
| Teams ↔ Users | M:N |
| Teams → Projects | 1:N |
| Projects → Sections | 1:N |
| Projects → Tasks | 1:N |
| Tasks → Tasks | Self-referencing |
| Tasks → Comments | 1:N |
| Tasks → Attachments | 1:N |
| Projects → Custom Fields | 1:N |
| Tasks ↔ Tags | M:N |

---

## Seed Data Methodology

Each table follows **research-backed statistical distributions**. Below is a summarized methodology.

### Organizations

- **Employees**: 5,000–10,000
- **Domains**: `.com` (60%), `.io` (40%)
- **Created**: ~6 months before simulation start

---

### Users

- **Roles**:
  - Engineering: 45%
  - Sales: 17%
  - Marketing: 12%
  - Product: 12%
  - Customer Success: 8%
  - Design: 6%

- **Email formats**:
  - `first.last@domain` (70%)
  - `flast@domain` (20%)
  - `first@domain` (10%)

- **Status**:
  - Active: 95%
  - Inactive: 5%

---

### Teams

- **Size**: 5–20 members
- **Types**:
  - Engineering (55%)
  - Product (17%)
  - Marketing (13%)
  - Operations (15%)

- **Leadership ratio**: 1 lead per ~9 members

---

### Projects

- **Projects per team**: 2–8
- **Status**: 90% active, 10% archived
- **Due dates**: 30% have deadlines
- **Creation pattern**: Mon–Wed peak, business hours

---

### Sections

Templates depend on project type:

- Sprint: `To Do → In Progress → In Review → Done`
- Bug Tracking: `New → Triaged → In Progress → Fixed → Closed`
- Campaigns: `Planning → In Progress → Review → Launched`

---

### Tasks

- **Tasks per project**: 20–100
- **Assignment**:
  - Assigned: 85%
  - Unassigned: 15%

- **Completion rates**:
  - Sprint: 70–85%
  - Bug tracking: 60–70%
  - Ongoing: 40–50%

- **Due date distribution**:
  - 1 week: 25%
  - 1 month: 40%
  - 1–3 months: 20%
  - None: 10%
  - Overdue: 5%

---

### Comments

- **Distribution**:
  - 0 comments: 40%
  - 1 comment: 30%
  - 2 comments: 15%
  - 3 comments: 10%
  - 4+ comments: 5%

- **Timing**: Mostly early in task lifecycle

---

### Attachments

- **Presence**: 20% of tasks
- **File types**:
  - Images: 35%
  - PDFs: 25%
  - Docs: 20%
  - Data files: 20%

---

### Tags

- **Usage**: 30% of tasks
- **Common tags**:
  `urgent`, `bug`, `blocked`, `needs-review`, `feature`, `performance`, `security`

---

## Data Sources and Research

### Primary References

- **US Census Bureau** – name distributions
- **Asana Anatomy of Work Reports** – task ownership & completion
- **GitHub Issue Trackers** – engineering task patterns
- **Asana Templates** – project & section structures
- **LinkedIn Org Charts** – team composition
- **Agile / Scrum Research** – sprint length, cycle time

---

## Consistency Guarantees

### Temporal Consistency

- Organization → Teams → Projects → Tasks → Comments
- Completion always occurs after creation
- Attachments and comments exist within task lifetime

### Relational Integrity

- Assignees belong to project teams
- Project owners are team members
- Custom field values match field definitions
- No user owns >30% of team workload

### Business Hours

- 85% of activity: Mon–Fri, 9 AM–6 PM
- 15% async/weekend activity
- Peak usage: Mon–Wed, 10 AM–12 PM

---

## Conclusion

This Asana seed data simulation delivers:

- ✅ **Enterprise-grade realism**
- ✅ **Research-backed distributions**
- ✅ **LLM-powered natural language content**
- ✅ **Strong temporal & relational guarantees**
- ✅ **Configurable scale for RL and analytics**

The resulting dataset closely mirrors real-world Asana usage and is ideal for **training, benchmarking, and evaluating intelligent systems in project management environments**.

