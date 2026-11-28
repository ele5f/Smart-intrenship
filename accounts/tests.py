from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

User = get_user_model()
PASSWORD = 'test-pass-123'


class AuthAndRbacTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        student_group = Group.objects.create(name='Student')
        lecturer_group = Group.objects.create(name='Lecturer')
        cls.student = User.objects.create_user('student1', password=PASSWORD,
                                               student_id='S2026001', faculty='Computing')
        cls.student.groups.add(student_group)
        cls.lecturer = User.objects.create_user('lecturer1', password=PASSWORD)
        cls.lecturer.groups.add(lecturer_group)
        cls.admin = User.objects.create_superuser('admin', password=PASSWORD)

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse('dashboard'))
        self.assertRedirects(response, f"{reverse('login')}?next={reverse('dashboard')}")

    def test_login_success_shows_dashboard(self):
        response = self.client.post(reverse('login'),
                                    {'username': 'student1', 'password': PASSWORD, 'remember': '1'},
                                    follow=True)
        self.assertRedirects(response, reverse('dashboard'))
        self.assertContains(response, 'Welcome back, student1!')
        self.assertContains(response, 'S2026001')

    def test_login_failure_shows_error(self):
        response = self.client.post(reverse('login'), {'username': 'student1', 'password': 'wrong'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Invalid username or password.')

    def test_remember_me_unchecked_expires_at_browser_close(self):
        self.client.post(reverse('login'), {'username': 'student1', 'password': PASSWORD})
        self.assertTrue(self.client.session.get_expire_at_browser_close())

    def test_logout(self):
        self.client.force_login(self.student)
        response = self.client.post(reverse('logout'), follow=True)
        self.assertRedirects(response, reverse('login'))
        self.assertContains(response, 'You have been logged out.')
        self.assertEqual(self.client.get(reverse('dashboard')).status_code, 302)

    def test_student_gets_403_on_lecturer_page(self):
        self.client.force_login(self.student)
        response = self.client.get(reverse('lecturer_dashboard'))
        self.assertEqual(response.status_code, 403)
        self.assertContains(response, 'This door stays locked', status_code=403)

    def test_lecturer_and_superuser_can_open_lecturer_page(self):
        for user in (self.lecturer, self.admin):
            self.client.force_login(user)
            self.assertEqual(self.client.get(reverse('lecturer_dashboard')).status_code, 200)
