from datetime import timedelta
import hashlib

from django.contrib.auth.models import User
from django.core import signing
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from apps.accounts.models import Invitation, PasswordResetToken, EmailVerification
from apps.tenants.models import Membership, Organization, Role
from apps.core.tenancy import get_request_organization
from apps.core.demo_data import seed_tenant_demo_data


class RegisterOrganizationView(APIView):
    permission_classes = [AllowAny]

    @transaction.atomic
    def post(self, request):
        email = (request.data.get('email') or '').strip().lower()
        password = request.data.get('password') or ''
        name = (request.data.get('name') or '').strip()
        organization_name = (request.data.get('organization_name') or '').strip()

        if not email or not password or not name or not organization_name:
            return Response({'detail': 'Name, email, password and organization name are required.'}, status=status.HTTP_400_BAD_REQUEST)
        if User.objects.filter(username=email).exists():
            return Response({'detail': 'An account with this email already exists.'}, status=status.HTTP_400_BAD_REQUEST)

        user = User.objects.create_user(username=email, email=email, password=password, first_name=name)
        slug = organization_name.lower().replace(' ', '-')
        base_slug = slug
        counter = 1
        while Organization.objects.filter(slug=slug).exists():
            slug = f'{base_slug}-{counter}'
            counter += 1

        organization = Organization.objects.create(name=organization_name, slug=slug)
        tenant_admin, _ = Role.objects.get_or_create(name='Tenant Admin')
        Membership.objects.create(organization=organization, user=user, role=tenant_admin)
        seed_tenant_demo_data(organization, user)

        return Response({'organization': {'id': str(organization.id), 'name': organization.name, 'slug': organization.slug}}, status=status.HTTP_201_CREATED)


class OrganizationsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        memberships = Membership.objects.select_related('organization', 'role').filter(user=request.user, is_active=True, organization__is_deleted=False)
        return Response([{
            'id': str(item.organization.id),
            'name': item.organization.name,
            'slug': item.organization.slug,
            'role': item.role.name,
        } for item in memberships])


class CurrentUserView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        memberships = Membership.objects.select_related('organization', 'role').filter(user=request.user, is_active=True)
        return Response({
            'id': str(request.user.id),
            'name': request.user.get_full_name() or request.user.username,
            'email': request.user.email,
            'organizations': [{
                'id': str(item.organization.id),
                'name': item.organization.name,
                'role': item.role.name,
            } for item in memberships],
        })


class PasswordResetRequestView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = (request.data.get('email') or '').strip().lower()
        user = User.objects.filter(email=email).first()
        if user:
            token = signing.dumps({'user_id': user.id, 'purpose': 'password_reset'}, salt='smartdesk.password-reset')
            PasswordResetToken.objects.create(
                user=user,
                token_hash=hashlib.sha256(token.encode()).hexdigest(),
                expires_at=timezone.now() + timedelta(hours=1),
            )
            send_mail('Reset your TriageStrand password', f'Password reset token: {token}', None, [user.email], fail_silently=True)
        return Response({'detail': 'If the account exists, password reset instructions have been sent.'})


class PasswordResetConfirmView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        token = request.data.get('token') or ''
        password = request.data.get('password') or ''
        if len(password) < 8:
            return Response({'detail': 'Password must contain at least 8 characters.'}, status=status.HTTP_400_BAD_REQUEST)
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        reset = PasswordResetToken.objects.filter(token_hash=token_hash, used_at=None, expires_at__gt=timezone.now()).select_related('user').first()
        if reset is None:
            return Response({'detail': 'Reset token is invalid or expired.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            payload = signing.loads(token, salt='smartdesk.password-reset', max_age=3600)
        except signing.BadSignature:
            return Response({'detail': 'Reset token is invalid or expired.'}, status=status.HTTP_400_BAD_REQUEST)
        if payload.get('purpose') != 'password_reset' or payload.get('user_id') != reset.user.id:
            return Response({'detail': 'Reset token is invalid.'}, status=status.HTTP_400_BAD_REQUEST)
        reset.user.set_password(password)
        reset.user.save(update_fields=['password'])
        reset.used_at = timezone.now()
        reset.save(update_fields=['used_at'])
        return Response({'detail': 'Password reset successfully.'})


class InviteUserView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        organization = get_request_organization(request)
        if organization is None:
            return Response({'detail': 'A valid organization context is required.'}, status=status.HTTP_400_BAD_REQUEST)
        email = (request.data.get('email') or '').strip().lower()
        role_name = request.data.get('role') or 'Support Agent'
        role, _ = Role.objects.get_or_create(name=role_name)
        if not email:
            return Response({'detail': 'Email is required.'}, status=status.HTTP_400_BAD_REQUEST)
        token = signing.dumps({'email': email, 'organization_id': str(organization.id), 'purpose': 'invitation'}, salt='smartdesk.invitation')
        invitation, _ = Invitation.objects.update_or_create(
            organization=organization,
            email=email,
            defaults={'role': role, 'invited_by': request.user, 'token_hash': hashlib.sha256(token.encode()).hexdigest(), 'expires_at': timezone.now() + timedelta(days=7), 'accepted_at': None},
        )
        send_mail('You have been invited to TriageStrand', f'Invitation token: {token}', None, [email], fail_silently=True)
        return Response({'id': str(invitation.id), 'email': email, 'role': role.name, 'expires_at': invitation.expires_at}, status=status.HTTP_201_CREATED)


class AcceptInvitationView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        token = request.data.get('token') or ''
        password = request.data.get('password') or ''
        name = (request.data.get('name') or '').strip()
        try:
            payload = signing.loads(token, salt='smartdesk.invitation', max_age=604800)
        except signing.BadSignature:
            return Response({'detail': 'Invitation is invalid or expired.'}, status=status.HTTP_400_BAD_REQUEST)
        if payload.get('purpose') != 'invitation':
            return Response({'detail': 'Invitation is invalid.'}, status=status.HTTP_400_BAD_REQUEST)
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        invitation = Invitation.objects.select_related('organization', 'role').filter(token_hash=token_hash, accepted_at=None, expires_at__gt=timezone.now()).first()
        if invitation is None:
            return Response({'detail': 'Invitation is invalid or expired.'}, status=status.HTTP_400_BAD_REQUEST)
        if len(password) < 8:
            return Response({'detail': 'Password must contain at least 8 characters.'}, status=status.HTTP_400_BAD_REQUEST)
        user = User.objects.filter(email=invitation.email).first()
        if user is None:
            user = User.objects.create_user(username=invitation.email, email=invitation.email, password=password, first_name=name)
        else:
            user.set_password(password)
            user.save(update_fields=['password'])
        Membership.objects.update_or_create(organization=invitation.organization, user=user, defaults={'role': invitation.role, 'is_active': True, 'invitation_status': 'accepted'})
        invitation.accepted_at = timezone.now()
        invitation.save(update_fields=['accepted_at'])
        return Response({'detail': 'Invitation accepted.', 'organization_id': str(invitation.organization.id)})


class UserManagementView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        organization = get_request_organization(request)
        if organization is None:
            return Response({'detail': 'A valid organization context is required.'}, status=status.HTTP_400_BAD_REQUEST)
        memberships = Membership.objects.select_related('user', 'role').filter(organization=organization)
        return Response([{
            'id': str(item.id),
            'user_id': item.user.id,
            'name': item.user.get_full_name() or item.user.username,
            'email': item.user.email,
            'role': item.role.name,
            'is_active': item.is_active and item.user.is_active,
        } for item in memberships])

    def patch(self, request):
        organization = get_request_organization(request)
        membership_id = request.data.get('membership_id')
        membership = Membership.objects.select_related('role', 'user').filter(id=membership_id, organization=organization).first()
        if membership is None:
            return Response({'detail': 'Membership not found.'}, status=status.HTTP_404_NOT_FOUND)
        if 'role' in request.data:
            role, _ = Role.objects.get_or_create(name=request.data['role'])
            membership.role = role
        if 'is_active' in request.data:
            membership.is_active = bool(request.data['is_active'])
        membership.save()
        return Response({'id': str(membership.id), 'role': membership.role.name, 'is_active': membership.is_active})


class EmailVerificationRequestView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        token = signing.dumps({'user_id': request.user.id, 'purpose': 'email_verification'}, salt='smartdesk.email-verification')
        verification, _ = EmailVerification.objects.update_or_create(
            user=request.user,
            defaults={'token_hash': hashlib.sha256(token.encode()).hexdigest(), 'expires_at': timezone.now() + timedelta(days=2), 'verified_at': None},
        )
        send_mail('Verify your TriageStrand email', f'Email verification token: {token}', None, [request.user.email], fail_silently=True)
        return Response({'detail': 'Verification email sent.', 'expires_at': verification.expires_at})


class EmailVerificationConfirmView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        token = request.data.get('token') or ''
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        verification = EmailVerification.objects.select_related('user').filter(token_hash=token_hash, verified_at=None, expires_at__gt=timezone.now()).first()
        if verification is None:
            return Response({'detail': 'Verification token is invalid or expired.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            payload = signing.loads(token, salt='smartdesk.email-verification', max_age=172800)
        except signing.BadSignature:
            return Response({'detail': 'Verification token is invalid or expired.'}, status=status.HTTP_400_BAD_REQUEST)
        if payload.get('purpose') != 'email_verification' or payload.get('user_id') != verification.user.id:
            return Response({'detail': 'Verification token is invalid.'}, status=status.HTTP_400_BAD_REQUEST)
        verification.verified_at = timezone.now()
        verification.save(update_fields=['verified_at'])
        return Response({'detail': 'Email verified successfully.'})


class LoginView(TokenObtainPairView):
    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        if response.status_code == 200:
            username = (request.data.get('username') or '').strip()
            user = User.objects.filter(username=username).first()
            if user:
                memberships = Membership.objects.filter(user=user, is_active=True, organization__is_deleted=False).select_related('organization')
                for membership in memberships:
                    if not membership.organization.tickets.exists():
                        seed_tenant_demo_data(membership.organization, user)
        return response
