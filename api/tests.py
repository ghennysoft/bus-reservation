from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from .models import AgencyProfile


User = get_user_model()


class AgencyOwnershipTests(APITestCase):
	def test_client_creating_agency_becomes_owner_and_member(self):
		user = User.objects.create_user(username='client1', password='pass12345', role=User.ROLE_CLIENT)
		other_client = User.objects.create_user(username='client2', password='pass12345', role=User.ROLE_CLIENT)

		self.client.force_authenticate(user=user)
		payload = {
			'name': 'Agence A',
			'phone': '0102030405',
			'address': 'Ville',
			'clients': [other_client.id],
		}
		res = self.client.post('/api/agencies/', payload, format='json')

		self.assertEqual(res.status_code, status.HTTP_201_CREATED)
		agency_id = res.data['id']
		self.assertEqual(res.data['created_by']['id'], user.id)

		agency = AgencyProfile.objects.get(id=agency_id)
		self.assertEqual(agency.created_by_id, user.id)
		self.assertTrue(agency.clients.filter(id=user.id).exists())
		self.assertTrue(agency.clients.filter(id=other_client.id).exists())

	def test_admin_cannot_create_agency(self):
		admin_user = User.objects.create_user(
			username='admin1',
			password='pass12345',
			role=User.ROLE_ADMIN,
			is_staff=True,
		)
		self.client.force_authenticate(user=admin_user)
		payload = {
			'name': 'Agence Interdite',
			'phone': '0102030405',
			'address': 'Ville',
		}
		res = self.client.post('/api/agencies/', payload, format='json')
		self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

