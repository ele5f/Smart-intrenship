from datetime import date

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework.test import APITestCase

from .models import InternshipRequest, StudentProfile

User = get_user_model()
STUDENTS = '/api/v1/students/'
REQUESTS = '/api/v1/requests/'


class InternshipApiTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        student_group = Group.objects.create(name='Student')
        lecturer_group = Group.objects.create(name='Lecturer')
        cls.owner = User.objects.create_user('owner', email='owner@example.com',
                                             first_name='Sara', last_name='Ali')
        cls.other = User.objects.create_user('other')
        cls.newcomer = User.objects.create_user('newcomer')
        for user in (cls.owner, cls.other, cls.newcomer):
            user.groups.add(student_group)
        cls.lecturer = User.objects.create_user('lecturer')
        cls.lecturer.groups.add(lecturer_group)
        cls.profile = StudentProfile.objects.create(
            user=cls.owner, student_id='S1', gpa='3.50', major='IT')
        cls.other_profile = StudentProfile.objects.create(
            user=cls.other, student_id='S2', gpa='3.00', major='CS')
        cls.req = InternshipRequest.objects.create(
            student=cls.profile, company_name='TechCorp', position='Backend Intern',
            start_date=date(2027, 2, 1), end_date=date(2027, 5, 1))
        cls.url = f'{REQUESTS}{cls.req.pk}/'

    def setUp(self):
        self.client.force_authenticate(self.owner)

    def payload(self, **changes):
        return {'student': self.profile.pk, 'company_name': 'DataWorks', 'position': 'Intern',
                'start_date': '2027-02-01', 'end_date': '2027-05-01', **changes}

    # --- CRUD ---
    def test_api_root_lists_router_endpoints(self):
        self.assertEqual(set(self.client.get('/api/v1/').data), {'students', 'requests'})

    def test_create_with_student_id_returns_nested_detail(self):
        r = self.client.post(REQUESTS, self.payload(status='APPROVED'), format='json')
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data['status'], 'PENDING')  # status is read-only
        self.assertEqual(r.data['student_detail']['full_name'], 'Sara Ali')
        self.assertEqual(r.data['student_detail']['email'], 'owner@example.com')

    def test_retrieve_put_patch_delete(self):
        self.assertEqual(self.client.get(self.url).status_code, 200)
        r = self.client.put(self.url, self.payload(company_name='NewCo'), format='json')
        self.assertEqual((r.status_code, r.data['company_name']), (200, 'NewCo'))
        r = self.client.patch(self.url, {'position': 'QA'}, format='json')
        self.assertEqual((r.status_code, r.data['position']), (200, 'QA'))
        self.assertEqual(self.client.delete(self.url).status_code, 204)
        self.assertEqual(self.client.get(self.url).status_code, 404)

    def test_list_has_no_n_plus_1(self):
        for i in range(5):
            InternshipRequest.objects.create(
                student=self.other_profile, company_name=f'C{i}', position='P',
                start_date=date(2027, 2, 1), end_date=date(2027, 5, 1))
        with self.assertNumQueries(1):
            self.assertEqual(len(self.client.get(REQUESTS).data), 6)

    # --- Validation ---
    def test_end_date_must_be_after_start_date(self):
        for end in ('2027-01-01', '2027-02-01'):
            r = self.client.post(REQUESTS, self.payload(end_date=end), format='json')
            self.assertEqual(r.status_code, 400)
            self.assertIn('end_date', r.data)

    def test_patch_one_date_is_checked_against_the_saved_one(self):
        r = self.client.patch(self.url, {'end_date': '2027-01-01'}, format='json')
        self.assertEqual(r.status_code, 400)

    def test_student_is_required(self):
        data = self.payload()
        del data['student']
        r = self.client.post(REQUESTS, data, format='json')
        self.assertEqual(r.status_code, 400)
        self.assertIn('student', r.data)

    def test_profile_create_gpa_and_duplicate(self):
        self.client.force_authenticate(self.newcomer)
        data = {'student_id': 'S3', 'gpa': '1.99', 'major': 'IT'}
        self.assertIn('gpa', self.client.post(STUDENTS, data, format='json').data)
        data['gpa'] = '2.00'
        self.assertEqual(self.client.post(STUDENTS, data, format='json').status_code, 201)
        self.assertEqual(StudentProfile.objects.get(student_id='S3').user, self.newcomer)
        data['student_id'] = 'S4'
        self.assertEqual(self.client.post(STUDENTS, data, format='json').status_code, 400)

    # --- approve / reject ---
    def test_lecturer_approves_and_rejects(self):
        self.client.force_authenticate(self.lecturer)
        for name, expected in (('approve', 'APPROVED'), ('reject', 'REJECTED')):
            r = self.client.post(f'{self.url}{name}/')
            self.assertEqual((r.status_code, r.data['data']['status']), (200, expected))
            self.req.refresh_from_db()
            self.assertEqual(self.req.status, expected)

    def test_student_cannot_approve(self):
        self.assertEqual(self.client.post(f'{self.url}approve/').status_code, 403)

    # --- Challenge A: writable nested serializer ---
    def nested(self, **changes):
        data = self.payload(student_detail={
            'student_id': 'S9', 'gpa': '3.10', 'major': 'AI', **changes})
        del data['student']
        return data

    def test_nested_create_makes_a_profile(self):
        self.client.force_authenticate(self.newcomer)
        r = self.client.post(REQUESTS, self.nested(), format='json')
        self.assertEqual(r.status_code, 201, r.data)
        self.assertEqual(r.data['student_detail']['student_id'], 'S9')
        self.assertEqual(self.newcomer.student_profile.major, 'AI')

    def test_nested_create_reuses_the_existing_profile(self):
        r = self.client.post(REQUESTS, self.nested(student_id='S1'), format='json')
        self.assertEqual(r.status_code, 201, r.data)
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.major, 'AI')

    def test_nested_patch_updates_the_profile(self):
        r = self.client.patch(self.url, {'student_detail': {'major': 'Security'}}, format='json')
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data['student_detail']['major'], 'Security')
        self.assertEqual(r.data['student_detail']['student_id'], 'S1')

    def test_nested_validation(self):
        for changes in ({'gpa': '1.00'}, {'student_id': 'S2'}):
            r = self.client.post(REQUESTS, self.nested(**changes), format='json')
            self.assertEqual(r.status_code, 400)
            self.assertIn('student_detail', r.data)

    # --- Challenge B: filter and search ---
    def test_filter_and_search(self):
        InternshipRequest.objects.create(
            student=self.profile, company_name='Other', position='P', status='APPROVED',
            start_date=date(2027, 2, 1), end_date=date(2027, 5, 1))
        for query, company in (('status=APPROVED', 'Other'), ('search=techcorp', 'TechCorp')):
            r = self.client.get(f'{REQUESTS}?{query}')
            self.assertEqual([x['company_name'] for x in r.data], [company])

    # --- Challenge C: permissions ---
    def test_anonymous_is_rejected(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(REQUESTS).status_code, 401)

    def test_other_users_can_only_read(self):
        for user in (self.other, self.lecturer):
            self.client.force_authenticate(user)
            self.assertEqual(self.client.get(self.url).status_code, 200)
            self.assertEqual(self.client.patch(self.url, {'position': 'X'}).status_code, 403)
            self.assertEqual(self.client.delete(self.url).status_code, 403)
        self.assertEqual(
            self.client.post(REQUESTS, self.payload(), format='json').status_code, 403)

    def test_student_cannot_create_for_someone_else(self):
        r = self.client.post(REQUESTS, self.payload(student=self.other_profile.pk), format='json')
        self.assertEqual(r.status_code, 400)
        self.assertIn('student', r.data)
