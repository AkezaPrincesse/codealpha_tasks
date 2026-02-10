from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from events.models import EventCategory, Event, Registration, EventFeedback
from accounts.models import UserProfile
from datetime import datetime, timedelta
import random


class Command(BaseCommand):
    help = 'Populate the database with sample data for testing'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Starting to populate database...'))

        # Create sample users
        self.create_users()

        # Create event categories
        self.create_categories()

        # Create sample events
        self.create_events()

        # Create sample registrations
        self.create_registrations()

        self.stdout.write(self.style.SUCCESS('Database populated successfully!'))

    def create_users(self):
        """Create sample users with profiles"""
        users_data = [
            {
                'username': 'admin',
                'email': 'admin@eventhub.com',
                'first_name': 'Admin',
                'last_name': 'User',
                'is_staff': True,
                'is_superuser': True,
                'is_organizer': True,
                'organizer_verified': True
            },
            {
                'username': 'john_organizer',
                'email': 'john@example.com',
                'first_name': 'John',
                'last_name': 'Smith',
                'is_organizer': True,
                'organizer_verified': True,
                'company': 'Tech Events Inc',
                'job_title': 'Event Manager'
            },
            {
                'username': 'sarah_organizer',
                'email': 'sarah@example.com',
                'first_name': 'Sarah',
                'last_name': 'Johnson',
                'is_organizer': True,
                'organizer_verified': True,
                'company': 'Community Events',
                'job_title': 'Community Manager'
            },
            {
                'username': 'mike_attendee',
                'email': 'mike@example.com',
                'first_name': 'Mike',
                'last_name': 'Wilson',
                'company': 'Software Solutions',
                'job_title': 'Developer'
            },
            {
                'username': 'emma_attendee',
                'email': 'emma@example.com',
                'first_name': 'Emma',
                'last_name': 'Davis',
                'company': 'Design Studio',
                'job_title': 'UX Designer'
            }
        ]

        for user_data in users_data:
            username = user_data['username']
            if not User.objects.filter(username=username).exists():
                user = User.objects.create_user(
                    username=username,
                    email=user_data['email'],
                    password='testpass123',
                    first_name=user_data['first_name'],
                    last_name=user_data['last_name'],
                    is_staff=user_data.get('is_staff', False),
                    is_superuser=user_data.get('is_superuser', False)
                )

                # Update profile
                profile = user.profile
                profile.is_organizer = user_data.get('is_organizer', False)
                profile.organizer_verified = user_data.get('organizer_verified', False)
                profile.company = user_data.get('company', '')
                profile.job_title = user_data.get('job_title', '')
                profile.phone_number = f'+1-555-{random.randint(1000, 9999)}'
                profile.city = random.choice(['New York', 'San Francisco', 'Chicago', 'Austin', 'Seattle'])
                profile.state = random.choice(['NY', 'CA', 'IL', 'TX', 'WA'])
                profile.save()

                self.stdout.write(f'Created user: {username}')

    def create_categories(self):
        """Create event categories"""
        categories_data = [
            {'name': 'Technology', 'description': 'Tech conferences, workshops, and meetups', 'color': '#007bff'},
            {'name': 'Business', 'description': 'Networking events, seminars, and conferences', 'color': '#28a745'},
            {'name': 'Arts & Culture', 'description': 'Art exhibitions, cultural events, and performances', 'color': '#dc3545'},
            {'name': 'Sports & Fitness', 'description': 'Sports events, fitness classes, and competitions', 'color': '#fd7e14'},
            {'name': 'Education', 'description': 'Workshops, training sessions, and academic events', 'color': '#6f42c1'},
            {'name': 'Food & Drink', 'description': 'Culinary events, tastings, and cooking classes', 'color': '#e83e8c'},
            {'name': 'Music', 'description': 'Concerts, festivals, and music events', 'color': '#20c997'},
            {'name': 'Health & Wellness', 'description': 'Health seminars, wellness workshops', 'color': '#17a2b8'}
        ]

        for category_data in categories_data:
            category, created = EventCategory.objects.get_or_create(
                name=category_data['name'],
                defaults={
                    'description': category_data['description'],
                    'color': category_data['color']
                }
            )
            if created:
                self.stdout.write(f'Created category: {category.name}')

    def create_events(self):
        """Create sample events"""
        categories = list(EventCategory.objects.all())
        organizers = list(User.objects.filter(profile__is_organizer=True))

        events_data = [
            {
                'title': 'Python Web Development Workshop',
                'short_description': 'Learn Django and Flask web frameworks in this hands-on workshop',
                'description': 'Join us for an intensive workshop covering modern Python web development. We\'ll cover Django, Flask, REST APIs, and deployment strategies. Perfect for beginners and intermediate developers.',
                'category': 'Technology',
                'venue_name': 'Tech Hub Downtown',
                'address': '123 Main Street',
                'city': 'San Francisco',
                'state': 'CA',
                'zip_code': '94102',
                'max_capacity': 50,
                'price': 75.00,
                'is_free': False,
                'is_featured': True,
                'contact_email': 'info@techhub.com',
                'contact_phone': '555-0123'
            },
            {
                'title': 'Startup Networking Night',
                'short_description': 'Connect with fellow entrepreneurs and investors',
                'description': 'Monthly networking event for startup founders, investors, and entrepreneurs. Great opportunity to meet like-minded people, share ideas, and make valuable connections.',
                'category': 'Business',
                'venue_name': 'Innovation Center',
                'address': '456 Business Ave',
                'city': 'Austin',
                'state': 'TX',
                'zip_code': '73301',
                'max_capacity': 100,
                'price': 0.00,
                'is_free': True,
                'is_featured': True,
                'contact_email': 'events@innovationcenter.com'
            },
            {
                'title': 'Digital Art Exhibition Opening',
                'short_description': 'Explore the future of digital art and NFTs',
                'description': 'Experience cutting-edge digital art from emerging and established artists. The exhibition explores themes of technology, society, and human connection in the digital age.',
                'category': 'Arts & Culture',
                'venue_name': 'Modern Art Gallery',
                'address': '789 Art District',
                'city': 'New York',
                'state': 'NY',
                'zip_code': '10001',
                'max_capacity': 75,
                'price': 15.00,
                'is_free': False,
                'is_featured': False,
                'contact_email': 'gallery@modernart.com'
            },
            {
                'title': 'Morning Yoga in the Park',
                'short_description': 'Start your day with mindful movement and meditation',
                'description': 'Join us for a peaceful morning yoga session in beautiful Central Park. All skill levels welcome. Bring your own mat or rent one at the venue.',
                'category': 'Sports & Fitness',
                'venue_name': 'Central Park Pavilion',
                'address': 'Central Park West',
                'city': 'New York',
                'state': 'NY',
                'zip_code': '10024',
                'max_capacity': 30,
                'price': 20.00,
                'is_free': False,
                'is_featured': False,
                'contact_email': 'yoga@centralpark.com'
            },
            {
                'title': 'Data Science Bootcamp',
                'short_description': 'Intensive 3-day data science training program',
                'description': 'Comprehensive bootcamp covering Python, machine learning, data visualization, and statistical analysis. Includes hands-on projects and real-world case studies.',
                'category': 'Education',
                'venue_name': 'Data Institute',
                'address': '321 Learning Lane',
                'city': 'Chicago',
                'state': 'IL',
                'zip_code': '60601',
                'max_capacity': 25,
                'price': 299.00,
                'is_free': False,
                'is_featured': True,
                'contact_email': 'bootcamp@datainstitute.com',
                'contact_phone': '555-0199'
            },
            {
                'title': 'Wine Tasting Evening',
                'short_description': 'Discover exceptional wines from around the world',
                'description': 'An evening of wine tasting featuring selections from renowned vineyards. Learn about wine pairing, tasting techniques, and the stories behind each bottle.',
                'category': 'Food & Drink',
                'venue_name': 'The Wine Cellar',
                'address': '654 Vine Street',
                'city': 'Seattle',
                'state': 'WA',
                'zip_code': '98101',
                'max_capacity': 40,
                'price': 65.00,
                'is_free': False,
                'is_featured': False,
                'contact_email': 'events@winecellar.com'
            },
            {
                'title': 'Jazz Under the Stars',
                'short_description': 'Outdoor jazz concert featuring local musicians',
                'description': 'Enjoy an evening of smooth jazz under the open sky. Featuring performances by acclaimed local jazz artists. Bring a blanket and enjoy this magical outdoor experience.',
                'category': 'Music',
                'venue_name': 'Riverside Amphitheater',
                'address': '987 River Road',
                'city': 'Austin',
                'state': 'TX',
                'zip_code': '73301',
                'max_capacity': 200,
                'price': 25.00,
                'is_free': False,
                'is_featured': False,
                'contact_email': 'tickets@riverside.com'
            },
            {
                'title': 'Mental Health Awareness Workshop',
                'short_description': 'Learn strategies for mental wellness and stress management',
                'description': 'Important workshop focusing on mental health awareness, stress management techniques, and building resilience. Led by licensed mental health professionals.',
                'category': 'Health & Wellness',
                'venue_name': 'Community Health Center',
                'address': '111 Wellness Way',
                'city': 'San Francisco',
                'state': 'CA',
                'zip_code': '94103',
                'max_capacity': 60,
                'price': 0.00,
                'is_free': True,
                'is_featured': False,
                'contact_email': 'wellness@healthcenter.org'
            }
        ]

        for event_data in events_data:
            category = EventCategory.objects.filter(name=event_data['category']).first()
            organizer = random.choice(organizers)

            # Generate dates
            start_date = timezone.now() + timedelta(days=random.randint(1, 60))
            end_date = start_date + timedelta(hours=random.randint(2, 8))
            reg_start = timezone.now() - timedelta(days=random.randint(1, 10))
            reg_end = start_date - timedelta(days=1)

            event, created = Event.objects.get_or_create(
                title=event_data['title'],
                defaults={
                    'short_description': event_data['short_description'],
                    'description': event_data['description'],
                    'category': category,
                    'organizer': organizer,
                    'start_datetime': start_date,
                    'end_datetime': end_date,
                    'registration_start': reg_start,
                    'registration_end': reg_end,
                    'venue_name': event_data['venue_name'],
                    'address': event_data['address'],
                    'city': event_data['city'],
                    'state': event_data['state'],
                    'zip_code': event_data['zip_code'],
                    'max_capacity': event_data['max_capacity'],
                    'price': event_data['price'],
                    'is_free': event_data['is_free'],
                    'is_featured': event_data['is_featured'],
                    'contact_email': event_data['contact_email'],
                    'contact_phone': event_data.get('contact_phone', ''),
                    'status': Event.PUBLISHED
                }
            )

            if created:
                self.stdout.write(f'Created event: {event.title}')

    def create_registrations(self):
        """Create sample registrations"""
        events = list(Event.objects.all())
        attendees = list(User.objects.filter(profile__is_organizer=False))

        for event in events:
            # Create random number of registrations (30-70% of capacity)
            num_registrations = random.randint(
                int(event.max_capacity * 0.3),
                int(event.max_capacity * 0.7)
            )

            selected_attendees = random.sample(
                attendees,
                min(num_registrations, len(attendees))
            )

            for attendee in selected_attendees:
                # Check if registration already exists
                if not Registration.objects.filter(event=event, user=attendee).exists():
                    registration = Registration.objects.create(
                        event=event,
                        user=attendee,
                        status=random.choice([Registration.CONFIRMED, Registration.PENDING]),
                        payment_amount=event.price,
                        payment_status='completed' if event.price == 0 else random.choice(['pending', 'completed']),
                        special_requirements=random.choice(['', 'Vegetarian meal', 'Wheelchair access', 'Large print materials'])
                    )

                    # Confirm some registrations
                    if registration.status == Registration.CONFIRMED:
                        registration.confirmation_date = timezone.now()
                        registration.save()

        self.stdout.write(f'Created registrations for {len(events)} events')
