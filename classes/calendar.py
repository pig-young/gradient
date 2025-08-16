import logging
from datetime import datetime, timedelta

class Calendar:
    def __init__(self, assignment_manager, activity_manager, project_manager):
        self.assignment_manager = assignment_manager
        self.activity_manager = activity_manager
        self.project_manager = project_manager

    @staticmethod
    def time_to_float(dt):
        return dt.hour + dt.minute / 60

    @staticmethod
    def preprocess_items(assignments, activities, px_per_hour=50):
        items = []
        # Add assignments
        for a in assignments:
            due = a['due_date'] if isinstance(a['due_date'], datetime) else datetime.fromisoformat(a['due_date'])
            top = Calendar.time_to_float(due) * px_per_hour
            items.append({
                'type': 'assignment',
                'name': a['name'],
                'color': a['color'],
                'due_date': due.isoformat(),
                'top': top,
                'height': 25,  # 30-min block
                'column': 0,
                'num_columns': 1,
            })
        # Add activities
        for act in activities:
            start = act['start_time'] if isinstance(act['start_time'], datetime) else datetime.fromisoformat(act['start_time'])
            end = act['end_time'] if isinstance(act['end_time'], datetime) else datetime.fromisoformat(act['end_time'])
            top = Calendar.time_to_float(start) * px_per_hour
            height = max((Calendar.time_to_float(end) - Calendar.time_to_float(start)) * px_per_hour, 25)
            items.append({
                'type': 'activity',
                'name': act['name'],
                'color': act['color'],
                'start_time': start.isoformat(),
                'end_time': end.isoformat(),
                'top': top,
                'height': height,
                'column': 0,
                'num_columns': 1,
                'duration': round((Calendar.time_to_float(end) - Calendar.time_to_float(start)), 1)
            })
        logging.debug(f'Preprocessed items: {items}')
        return items

    def get_week_data(self, user_id, start_date=None):
        # Returns a list of 7 days, each with all items for that day, preprocessed for the weekly view
        projects = self.project_manager.get_user_projects(user_id)
        if start_date is None:
            today = datetime.now().date()
        else:
            today = start_date
        week_days = []
        for i in range(7):
            day = today + timedelta(days=i)
            assignments = []
            activities = []
            for project in projects:
                for a in self.assignment_manager.get_project_assignments(str(project.id)):
                    if a.due_date.date() == day:
                        assignments.append({
                            'name': a.name,
                            'color': a.color,
                            'due_date': a.due_date,
                        })
                for act in self.activity_manager.get_project_activities(str(project.id)):
                    if act.start_time.date() <= day <= act.end_time.date():
                        # Only include if the activity is on this day
                        # For multi-day activities, you may want to split or adjust
                        activities.append({
                            'name': act.name,
                            'color': act.color,
                            'start_time': act.start_time,
                            'end_time': act.end_time,
                        })
            items = self.preprocess_items(assignments, activities)
            # If no items, add a dummy for debugging
            if not items and i == 0:
                now = datetime.now()
                items.append({
                    'type': 'assignment',
                    'name': 'Dummy Assignment',
                    'color': '#facc15',
                    'due_date': now.replace(hour=10, minute=0, second=0, microsecond=0).isoformat(),
                    'top': 10 * 50,
                    'height': 25,
                    'column': 0,
                    'num_columns': 1,
                })
                items.append({
                    'type': 'activity',
                    'name': 'Dummy Activity',
                    'color': '#06b6d4',
                    'start_time': now.replace(hour=12, minute=0, second=0, microsecond=0).isoformat(),
                    'end_time': now.replace(hour=14, minute=0, second=0, microsecond=0).isoformat(),
                    'top': 12 * 50,
                    'height': 2 * 50,
                    'column': 0,
                    'num_columns': 1,
                    'duration': 2.0
                })
            week_days.append({
                'date': day.isoformat(),
                'short': day.strftime('%a').upper(),
                'day': day.day,
                'label': day.strftime('%A, %b %d'),
                'items': items
            })
        logging.debug(f'Week days data: {week_days}')
        return week_days

    def get_day_data(self, user_id, date=None):
        # Returns all items for a specific day, grouped by project for the daily view
        projects = self.project_manager.get_user_projects(user_id)
        if date is None:
            today = datetime.now().date()
        else:
            today = date
        items_today_by_project = []
        for project in projects:
            todays_assignments = [a for a in self.assignment_manager.get_project_assignments(str(project.id)) if a.due_date.date() == today]
            todays_activities = [act for act in self.activity_manager.get_project_activities(str(project.id)) if act.start_time.date() <= today <= act.end_time.date()]
            combined = []
            for a in todays_assignments:
                combined.append({'type': 'assignment', **a.to_dict()})
            for act in todays_activities:
                combined.append({'type': 'activity', **act.to_dict()})
            # Sort by due_date for assignments, start_time for activities
            combined_sorted = sorted(combined, key=lambda x: x['due_date'] if x['type'] == 'assignment' else x['start_time'])
            if combined_sorted:
                items_today_by_project.append({
                    'project_name': project.name,
                    'project_id': str(project.id),
                    'project_label_color': (combined_sorted[0]['color'] if combined_sorted else '#a5b4fc'),
                    'items': combined_sorted
                })
        return items_today_by_project
