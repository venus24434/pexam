#!/usr/bin/env python3

import os
import re

# Read URLs from core/urls.py
with open('core/urls.py', 'r') as f:
    urls_content = f.read()

# Extract view names from URL patterns
view_pattern = r"path\([^,]+,\s*views\.(\w+)"
view_names = re.findall(view_pattern, urls_content)

print("=== URL PATTERNS AND VIEWS ===")
for view in sorted(set(view_names)):
    print(f"- {view}")

print(f"\nTotal unique views: {len(set(view_names))}")

# Check which views are implemented vs placeholders
with open('core/views.py', 'r') as f:
    views_content = f.read()

print("\n=== PLACEHOLDER VIEWS (need implementation) ===")
placeholder_views = []
for view in set(view_names):
    # Check if view exists and is a placeholder
    if f"def {view}(" in views_content:
        # Extract the function content
        start = views_content.find(f"def {view}(")
        if start != -1:
            # Find the next function or end of file
            next_def = views_content.find("\ndef ", start + 1)
            if next_def == -1:
                func_content = views_content[start:]
            else:
                func_content = views_content[start:next_def]
            
            # Check if it's a placeholder
            if ("return JsonResponse({'success': True})" in func_content or 
                "return render(request, 'core/" in func_content and len(func_content.split('\n')) < 10):
                placeholder_views.append(view)
                print(f"- {view}")
    else:
        print(f"- {view} (MISSING FUNCTION)")

print(f"\nPlaceholder views: {len(placeholder_views)}")

# Check existing templates
print("\n=== EXISTING TEMPLATES ===")
template_dir = "templates"
for root, dirs, files in os.walk(template_dir):
    for file in files:
        if file.endswith('.html'):
            rel_path = os.path.relpath(os.path.join(root, file), template_dir)
            print(f"- {rel_path}")

# Expected templates based on views
print("\n=== EXPECTED TEMPLATES (based on common patterns) ===")
expected_templates = [
    "core/admin/subjects_list.html",
    "core/admin/exams_list.html", 
    "core/admin/tests_list.html",
    "core/admin/quizzes_list.html",
    "core/admin/finance_dashboard.html",
    "core/admin/results_dashboard.html",
    "core/admin/configurations.html",
    "core/admin/settings_dashboard.html",
    "core/admin/exam_control.html",
    "core/staff/login.html",
    "core/staff/dashboard.html",
    "core/student/result.html",
]

for template in expected_templates:
    template_path = os.path.join("templates", template)
    if os.path.exists(template_path):
        print(f"✓ {template}")
    else:
        print(f"✗ {template} (MISSING)")