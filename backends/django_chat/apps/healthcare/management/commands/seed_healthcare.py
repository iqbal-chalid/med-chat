from datetime import date, time

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify

from apps.healthcare.models import (
    Department,
    Doctor,
    DoctorAssignment,
    DoctorSchedule,
    HealthcareFacility,
    MedicalSpecialty,
)

START_DATE = date(2026, 11, 1)
END_DATE = date(2026, 12, 31)


class Command(BaseCommand):
    help = "Seed demo healthcare facilities, doctors, and schedules."

    def handle(self, *args, **options):
        with transaction.atomic():
            facilities = self.create_facilities()
            departments = self.create_departments(facilities)
            self.create_doctors(facilities, departments)

        self.stdout.write("")
        self.stdout.write(
            self.style.SUCCESS("Healthcare demo data successfully seeded.")
        )
        self.stdout.write(f"Schedule period: {START_DATE} to {END_DATE}")

    def create_facilities(self):
        self.stdout.write("Creating healthcare facilities...")

        hospital, _ = HealthcareFacility.objects.update_or_create(
            name="RS Bina Medika",
            defaults={
                "facility_type": HealthcareFacility.FacilityType.HOSPITAL,
                "description": (
                    "A fictional general hospital providing "
                    "specialist and outpatient services."
                ),
                "address_line_1": "Jl. Gatot Subroto No. 88",
                "district": "Cibodas",
                "city": "Tangerang",
                "province": "Banten",
                "postal_code": "15138",
                "country": "Indonesia",
                "latitude": -6.202400,
                "longitude": 106.616700,
                "phone": "0215551001",
                "email": "info@binamedika.example",
                "website": "https://binamedika.example",
                "timezone": "Asia/Jakarta",
                "is_active": True,
            },
        )

        clinic, _ = HealthcareFacility.objects.update_or_create(
            name="Klinik Pratama Harmoni",
            defaults={
                "facility_type": HealthcareFacility.FacilityType.CLINIC,
                "parent": hospital,
                "description": (
                    "A primary care clinic with general practitioners "
                    "and internal medicine consultations."
                ),
                "address_line_1": "Jl. Merdeka No. 25",
                "district": "Karawaci",
                "city": "Tangerang",
                "province": "Banten",
                "postal_code": "15115",
                "country": "Indonesia",
                "latitude": -6.187800,
                "longitude": 106.632100,
                "phone": "0215551002",
                "email": "info@harmoni.example",
                "timezone": "Asia/Jakarta",
                "is_active": True,
            },
        )

        clinic_ia, _ = HealthcareFacility.objects.update_or_create(
            name="Klinik Ibu dan Anak Pelita",
            defaults={
                "facility_type": HealthcareFacility.FacilityType.CLINIC,
                "parent": None,
                "description": (
                    "A fictional clinic focused on maternal " "and child healthcare."
                ),
                "address_line_1": "Jl. Imam Bonjol No. 17",
                "district": "Cipondoh",
                "city": "Tangerang",
                "province": "Banten",
                "postal_code": "15148",
                "country": "Indonesia",
                "latitude": -6.190500,
                "longitude": 106.660200,
                "phone": "0215551003",
                "email": "info@pelita.example",
                "timezone": "Asia/Jakarta",
                "is_active": True,
            },
        )

        self.stdout.write(self.style.SUCCESS("  Created 3 facilities."))

        return {
            "hospital": hospital,
            "harmoni": clinic,
            "pelita": clinic_ia,
        }

    def create_departments(self, facilities):
        self.stdout.write("Creating departments...")

        department_specs = {
            "hospital": [
                "Internal Medicine",
                "Pediatrics",
                "Cardiology",
                "Obstetrics and Gynecology",
                "Neurology",
                "General Surgery",
            ],
            "harmoni": [
                "General Practice",
                "Internal Medicine",
            ],
            "pelita": [
                "Pediatrics",
                "Obstetrics and Gynecology",
                "General Practice",
            ],
        }

        departments = {}

        for facility_key, names in department_specs.items():
            facility = facilities[facility_key]

            for name in names:
                department, _ = Department.objects.update_or_create(
                    facility=facility,
                    name=name,
                    defaults={
                        "description": f"{name} services at {facility.name}.",
                        "is_active": True,
                    },
                )

                departments[(facility_key, name)] = department

        self.stdout.write(
            self.style.SUCCESS(f"  Created or updated {len(departments)} departments.")
        )

        return departments

    def create_doctors(self, facilities, departments):
        self.stdout.write("Creating doctors and schedules...")

        # Weekday values:
        # Monday=0, Tuesday=1, Wednesday=2, Thursday=3,
        # Friday=4, Saturday=5, Sunday=6.
        #
        # Each session is:
        # (session name, start time, end time)

        doctors = [
            {
                "name": "Andi Pratama",
                "title": "dr.",
                "bio": "Specialist in internal medicine.",
                "assignments": [
                    {
                        "facility": "hospital",
                        "department": "Internal Medicine",
                        "specialty": "Internal Medicine",
                        "position": "Internal Medicine Specialist",
                        "fee": "250000.00",
                        "schedule": {
                            0: [("Morning", time(8), time(12))],
                            2: [("Morning", time(8), time(12))],
                            4: [("Morning", time(8), time(12))],
                        },
                    },
                    {
                        "facility": "harmoni",
                        "department": "Internal Medicine",
                        "specialty": "Internal Medicine",
                        "position": "Consulting Physician",
                        "fee": "200000.00",
                        "schedule": {
                            1: [("Evening", time(16), time(20))],
                            3: [("Evening", time(16), time(20))],
                        },
                    },
                ],
            },
            {
                "name": "Siti Rahma",
                "title": "dr.",
                "bio": "Pediatric specialist focused on child health.",
                "assignments": [
                    {
                        "facility": "hospital",
                        "department": "Pediatrics",
                        "specialty": "Pediatrics",
                        "position": "Pediatric Specialist",
                        "fee": "275000.00",
                        "schedule": {
                            1: [("Morning", time(9), time(13))],
                            3: [("Morning", time(9), time(13))],
                            5: [("Morning", time(9), time(13))],
                        },
                    },
                    {
                        "facility": "pelita",
                        "department": "Pediatrics",
                        "specialty": "Pediatrics",
                        "position": "Pediatric Specialist",
                        "fee": "225000.00",
                        "schedule": {
                            0: [("Afternoon", time(14), time(18))],
                            2: [("Afternoon", time(14), time(18))],
                            4: [("Afternoon", time(14), time(18))],
                        },
                    },
                ],
            },
            {
                "name": "Budi Santoso",
                "title": "dr.",
                "bio": "Cardiologist with outpatient consultation experience.",
                "assignments": [
                    {
                        "facility": "hospital",
                        "department": "Cardiology",
                        "specialty": "Cardiology",
                        "position": "Cardiologist",
                        "fee": "350000.00",
                        "schedule": {
                            0: [("Morning", time(8), time(12))],
                            2: [("Afternoon", time(13), time(17))],
                            3: [("Morning", time(8), time(12))],
                        },
                    },
                ],
            },
            {
                "name": "Maya Lestari",
                "title": "dr.",
                "bio": "Obstetrician and gynecologist.",
                "assignments": [
                    {
                        "facility": "hospital",
                        "department": "Obstetrics and Gynecology",
                        "specialty": "Obstetrics and Gynecology",
                        "position": "Obstetrician and Gynecologist",
                        "fee": "325000.00",
                        "schedule": {
                            1: [("Morning", time(8), time(12))],
                            4: [("Morning", time(8), time(12))],
                        },
                    },
                    {
                        "facility": "pelita",
                        "department": "Obstetrics and Gynecology",
                        "specialty": "Obstetrics and Gynecology",
                        "position": "Consulting Specialist",
                        "fee": "275000.00",
                        "schedule": {
                            2: [("Morning", time(9), time(13))],
                            5: [("Morning", time(9), time(13))],
                        },
                    },
                ],
            },
            {
                "name": "Rina Putri",
                "title": "dr.",
                "bio": "Neurologist specializing in nervous system disorders.",
                "assignments": [
                    {
                        "facility": "hospital",
                        "department": "Neurology",
                        "specialty": "Neurology",
                        "position": "Neurologist",
                        "fee": "300000.00",
                        "schedule": {
                            0: [("Afternoon", time(13), time(17))],
                            2: [("Afternoon", time(13), time(17))],
                        },
                    },
                ],
            },
            {
                "name": "Dimas Saputra",
                "title": "dr.",
                "bio": "General surgeon providing surgical consultations.",
                "assignments": [
                    {
                        "facility": "hospital",
                        "department": "General Surgery",
                        "specialty": "General Surgery",
                        "position": "General Surgeon",
                        "fee": "325000.00",
                        "schedule": {
                            1: [("Afternoon", time(13), time(17))],
                            3: [("Afternoon", time(13), time(17))],
                        },
                    },
                ],
            },
            {
                "name": "Farhan Hidayat",
                "title": "dr.",
                "bio": "General practitioner providing primary care.",
                "assignments": [
                    {
                        "facility": "harmoni",
                        "department": "General Practice",
                        "specialty": "General Practice",
                        "position": "General Practitioner",
                        "fee": "100000.00",
                        "schedule": {
                            0: [("Morning", time(8), time(12))],
                            1: [("Morning", time(8), time(12))],
                            2: [("Morning", time(8), time(12))],
                            3: [("Morning", time(8), time(12))],
                            4: [("Morning", time(8), time(12))],
                            5: [("Morning", time(8), time(12))],
                        },
                    },
                ],
            },
            {
                "name": "Nadia Permata",
                "title": "dr.",
                "bio": "General practitioner with a focus on family medicine.",
                "assignments": [
                    {
                        "facility": "harmoni",
                        "department": "General Practice",
                        "specialty": "General Practice",
                        "position": "General Practitioner",
                        "fee": "125000.00",
                        "schedule": {
                            0: [("Afternoon", time(14), time(19))],
                            2: [("Afternoon", time(14), time(19))],
                            4: [("Afternoon", time(14), time(19))],
                        },
                    },
                ],
            },
            {
                "name": "Citra Dewi",
                "title": "dr.",
                "bio": "Pediatrician providing child growth and health consultations.",
                "assignments": [
                    {
                        "facility": "pelita",
                        "department": "Pediatrics",
                        "specialty": "Pediatrics",
                        "position": "Pediatric Specialist",
                        "fee": "225000.00",
                        "schedule": {
                            0: [("Morning", time(8), time(12))],
                            3: [("Morning", time(8), time(12))],
                            5: [("Morning", time(8), time(12))],
                        },
                    },
                ],
            },
            {
                "name": "Reza Maulana",
                "title": "dr.",
                "bio": "Internal medicine specialist providing adult consultations.",
                "assignments": [
                    {
                        "facility": "harmoni",
                        "department": "Internal Medicine",
                        "specialty": "Internal Medicine",
                        "position": "Internal Medicine Specialist",
                        "fee": "200000.00",
                        "schedule": {
                            1: [("Morning", time(9), time(13))],
                            3: [("Morning", time(9), time(13))],
                            5: [("Morning", time(9), time(13))],
                        },
                    },
                ],
            },
        ]

        for doctor_data in doctors:
            doctor, _ = Doctor.objects.update_or_create(
                full_name=doctor_data["name"],
                defaults={
                    "professional_title": doctor_data["title"],
                    "bio": doctor_data["bio"],
                    "is_active": True,
                },
            )

            for assignment_data in doctor_data["assignments"]:
                facility_key = assignment_data["facility"]
                facility = facilities[facility_key]

                department = departments[(facility_key, assignment_data["department"])]

                specialty_name = assignment_data["specialty"]
                specialty, _ = MedicalSpecialty.objects.update_or_create(
                    name=specialty_name,
                    defaults={
                        "code": slugify(specialty_name),
                        "description": f"{specialty_name} medical specialty.",
                        "is_active": True,
                    },
                )

                assignment, _ = DoctorAssignment.objects.update_or_create(
                    doctor=doctor,
                    facility=facility,
                    department=department,
                    effective_from=START_DATE,
                    defaults={
                        "specialty": specialty,
                        "position_title": assignment_data["position"],
                        "consultation_fee": assignment_data["fee"],
                        "effective_to": END_DATE,
                        "is_active": True,
                    },
                )

                for weekday, sessions in assignment_data["schedule"].items():
                    for session_name, start_time, end_time in sessions:
                        DoctorSchedule.objects.update_or_create(
                            assignment=assignment,
                            weekday=weekday,
                            session_name=session_name,
                            effective_from=START_DATE,
                            defaults={
                                "start_time": start_time,
                                "end_time": end_time,
                                "effective_to": END_DATE,
                                "notes": "Demo consultation schedule",
                                "is_active": True,
                            },
                        )

        self.stdout.write(
            self.style.SUCCESS(f"  Created or updated {len(doctors)} doctors.")
        )
