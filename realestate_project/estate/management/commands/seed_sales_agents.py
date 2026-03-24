#!/usr/bin/env python
"""
Django management command to seed 20 sales agents
"""
import os
import sys
import django
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.db import transaction
from estate.models import Position

User = get_user_model()

class Command(BaseCommand):
    help = 'Seed 20 sales agents with realistic data'

    def handle(self, *args, **options):
        # Ensure we're in the right directory
        os.chdir(os.path.dirname(os.path.abspath(__file__)))
        
        # Sales agent data
        sales_agents = [
            {
                'username': 'john.smith',
                'email': 'john.smith@realestate.com',
                'first_name': 'John',
                'last_name': 'Smith',
                'password1': 'SalesAgent123!',
                'password2': 'SalesAgent123!',
                'gender': 'M',
                'contact': '+251911234567',
                'company_name': 'Premium Properties Ltd',
                'company_website': 'https://premiumproperties.com',
                'city': 'Addis Ababa',
                'state': 'Addis Ababa',
                'country': 'Ethiopia',
            },
            {
                'username': 'sarah.johnson',
                'email': 'sarah.johnson@realestate.com',
                'first_name': 'Sarah',
                'last_name': 'Johnson',
                'password1': 'SalesAgent456!',
                'password2': 'SalesAgent456!',
                'gender': 'F',
                'contact': '+251912345678',
                'company_name': 'Elite Real Estate',
                'company_website': 'https://eliterealestate.com',
                'city': 'Addis Ababa',
                'state': 'Addis Ababa',
                'country': 'Ethiopia',
            },
            {
                'username': 'michael.brown',
                'email': 'michael.brown@realestate.com',
                'first_name': 'Michael',
                'last_name': 'Brown',
                'password1': 'SalesAgent789!',
                'password2': 'SalesAgent789!',
                'gender': 'M',
                'contact': '+251923456789',
                'company_name': 'Golden Horizons Realty',
                'company_website': 'https://goldenhorizons.com',
                'city': 'Addis Ababa',
                'state': 'Addis Ababa',
                'country': 'Ethiopia',
            },
            {
                'username': 'emily.davis',
                'email': 'emily.davis@realestate.com',
                'first_name': 'Emily',
                'last_name': 'Davis',
                'password1': 'SalesAgent012!',
                'password2': 'SalesAgent012!',
                'gender': 'F',
                'contact': '+251934567890',
                'company_name': 'Dream Homes Real Estate',
                'company_website': 'https://dreamhomes.com',
                'city': 'Addis Ababa',
                'state': 'Addis Ababa',
                'country': 'Ethiopia',
            },
            {
                'username': 'david.wilson',
                'email': 'david.wilson@realestate.com',
                'first_name': 'David',
                'last_name': 'Wilson',
                'password1': 'SalesAgent345!',
                'password2': 'SalesAgent345!',
                'gender': 'M',
                'contact': '+251945678912',
                'company_name': 'Metropolitan Properties',
                'company_website': 'https://metropolitanproperties.com',
                'city': 'Addis Ababa',
                'state': 'Addis Ababa',
                'country': 'Ethiopia',
            },
            {
                'username': 'lisa.anderson',
                'email': 'lisa.anderson@realestate.com',
                'first_name': 'Lisa',
                'last_name': 'Anderson',
                'password1': 'SalesAgent678!',
                'password2': 'SalesAgent678!',
                'gender': 'F',
                'contact': '+251912345678',
                'company_name': 'Sunshine Realty',
                'company_website': 'https://sunshinerealty.com',
                'city': 'Addis Ababa',
                'state': 'Addis Ababa',
                'country': 'Ethiopia',
            },
            {
                'username': 'robert.taylor',
                'email': 'robert.taylor@realestate.com',
                'first_name': 'Robert',
                'last_name': 'Taylor',
                'password1': 'SalesAgent901!',
                'password2': 'SalesAgent901!',
                'gender': 'M',
                'contact': '+251956789012',
                'company_name': 'Urban Living Properties',
                'company_website': 'https://urbanliving.com',
                'city': 'Addis Ababa',
                'state': 'Addis Ababa',
                'country': 'Ethiopia',
            },
            {
                'username': 'jennifer.white',
                'email': 'jennifer.white@realestate.com',
                'first_name': 'Jennifer',
                'last_name': 'White',
                'password1': 'SalesAgent234!',
                'password2': 'SalesAgent234!',
                'gender': 'F',
                'contact': '+251978901234',
                'company_name': 'Heritage Real Estate',
                'company_website': 'https://heritagerealestate.com',
                'city': 'Addis Ababa',
                'state': 'Addis Ababa',
                'country': 'Ethiopia',
            },
            {
                'username': 'william.martinez',
                'email': 'william.martinez@realestate.com',
                'first_name': 'William',
                'last_name': 'Martinez',
                'password1': 'SalesAgent567!',
                'password2': 'SalesAgent567!',
                'gender': 'M',
                'contact': '+251945678901',
                'company_name': 'Paradise Properties',
                'company_website': 'https://paradiseproperties.com',
                'city': 'Addis Ababa',
                'state': 'Addis Ababa',
                'country': 'Ethiopia',
            },
            {
                'username': 'jessica.thompson',
                'email': 'jessica.thompson@realestate.com',
                'first_name': 'Jessica',
                'last_name': 'Thompson',
                'password1': 'SalesAgent890!',
                'password2': 'SalesAgent890!',
                'gender': 'F',
                'contact': '+251923456789',
                'company_name': 'Coastal Living Realty',
                'company_website': 'https://coastalliving.com',
                'city': 'Addis Ababa',
                'state': 'Addis Ababa',
                'country': 'Ethiopia',
            },
            {
                'username': 'daniel.jackson',
                'email': 'daniel.jackson@realestate.com',
                'first_name': 'Daniel',
                'last_name': 'Jackson',
                'password1': 'SalesAgent123!',
                'password2': 'SalesAgent123!',
                'gender': 'M',
                'contact': '+251934567890',
                'company_name': 'Mountain View Properties',
                'company_website': 'https://mountainview.com',
                'city': 'Addis Ababa',
                'state': 'Addis Ababa',
                'country': 'Ethiopia',
            },
            {
                'username': 'susan.miller',
                'email': 'susan.miller@realestate.com',
                'first_name': 'Susan',
                'last_name': 'Miller',
                'password1': 'SalesAgent456!',
                'password2': 'SalesAgent456!',
                'gender': 'F',
                'contact': '+251912345678',
                'company_name': 'Riverside Realty',
                'company_website': 'https://riversiderealty.com',
                'city': 'Addis Ababa',
                'state': 'Addis Ababa',
                'country': 'Ethiopia',
            },
            {
                'username': 'christopher.lee',
                'email': 'christopher.lee@realestate.com',
                'first_name': 'Christopher',
                'last_name': 'Lee',
                'password1': 'SalesAgent789!',
                'password2': 'SalesAgent789!',
                'gender': 'M',
                'contact': '+251945678901',
                'company_name': 'Green Valley Properties',
                'company_website': 'https://greenvalley.com',
                'city': 'Addis Ababa',
                'state': 'Addis Ababa',
                'country': 'Ethiopia',
            },
            {
                'username': 'nancy.harris',
                'email': 'nancy.harris@realestate.com',
                'first_name': 'Nancy',
                'last_name': 'Harris',
                'password1': 'SalesAgent345!',
                'password2': 'SalesAgent345!',
                'gender': 'F',
                'contact': '+251967890123',
                'company_name': 'Blue Sky Properties',
                'company_website': 'https://blueskyproperties.com',
                'city': 'Addis Ababa',
                'state': 'Addis Ababa',
                'country': 'Ethiopia',
            },
            {
                'username': 'mark.robinson',
                'email': 'mark.robinson@realestate.com',
                'first_name': 'Mark',
                'last_name': 'Robinson',
                'password1': 'SalesAgent678!',
                'password2': 'SalesAgent678!',
                'gender': 'M',
                'contact': '+251945678901',
                'company_name': 'Sunset Properties',
                'company_website': 'https://sunsetproperties.com',
                'city': 'Addis Ababa',
                'state': 'Addis Ababa',
                'country': 'Ethiopia',
            },
            {
                'username': 'patricia.clark',
                'email': 'patricia.clark@realestate.com',
                'first_name': 'Patricia',
                'last_name': 'Clark',
                'password1': 'SalesAgent901!',
                'password2': 'SalesAgent901!',
                'gender': 'F',
                'contact': '+251923456789',
                'company_name': 'Forest View Properties',
                'company_website': 'https://forestview.com',
                'city': 'Addis Ababa',
                'state': 'Addis Ababa',
                'country': 'Ethiopia',
            },
            {
                'username': 'paul.walker',
                'email': 'paul.walker@realestate.com',
                'first_name': 'Paul',
                'last_name': 'Walker',
                'password1': 'SalesAgent567!',
                'password2': 'SalesAgent567!',
                'gender': 'M',
                'contact': '+251978901234',
                'company_name': 'Lakeview Properties',
                'company_website': 'https://lakeview.com',
                'city': 'Addis Ababa',
                'state': 'Addis Ababa',
                'country': 'Ethiopia',
            },
            {
                'username': 'mary.garcia',
                'email': 'mary.garcia@realestate.com',
                'first_name': 'Mary',
                'last_name': 'Garcia',
                'password1': 'SalesAgent234!',
                'password2': 'SalesAgent234!',
                'gender': 'F',
                'contact': '+251934567890',
                'company_name': 'Hilltop Properties',
                'company_website': 'https://hilltop.com',
                'city': 'Addis Ababa',
                'state': 'Addis Ababa',
                'country': 'Ethiopia',
            }
        ]

        # Get or create a default position for sales agents
        position, created = Position.objects.get_or_create(
            name="Sales Agent",
            defaults={'description': 'Real estate sales agent responsible for property sales'}
        )

        created_count = 0
        updated_count = 0

        with transaction.atomic():
            for agent_data in sales_agents:
                # Check if user already exists
                if User.objects.filter(username=agent_data['username']).exists():
                    self.stdout.write(f"User '{agent_data['username']}' already exists. Skipping.")
                    continue
                
                if User.objects.filter(email=agent_data['email']).exists():
                    self.stdout.write(f"Email '{agent_data['email']}' already exists. Skipping.")
                    continue

                try:
                    # Create the user
                    user = User.objects.create_user(
                        username=agent_data['username'],
                        email=agent_data['email'],
                        password=agent_data['password1'],
                        first_name=agent_data['first_name'],
                        last_name=agent_data['last_name'],
                        gender=agent_data['gender'],
                        contact=agent_data['contact'],
                        company_name=agent_data['company_name'],
                        company_website=agent_data['company_website'],
                        city=agent_data['city'],
                        state=agent_data['state'],
                        country=agent_data['country'],
                        is_salesagent=True,
                        is_active=True,
                        is_staff=False,
                        is_superuser=False
                    )

                    # Set the password properly
                    user.set_password(agent_data['password1'])
                    
                    self.stdout.write(self.style.SUCCESS(f"Created sales agent: {user.get_full_name()} ({user.username})"))
                    created_count += 1

                except Exception as e:
                    self.stdout.write(self.style.ERROR(f"Error creating sales agent {agent_data['username']}: {str(e)}"))

        self.stdout.write(self.style.SUCCESS("\nSeeding completed!"))
        self.stdout.write(self.style.SUCCESS(f"Created: {created_count} new sales agents"))
        self.stdout.write(self.style.SUCCESS(f"Skipped: {len(sales_agents) - created_count} existing users"))
