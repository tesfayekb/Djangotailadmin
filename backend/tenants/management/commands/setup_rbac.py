from django.core.management.base import BaseCommand
from django_tenants.utils import schema_context
from tenants.models import Client
from tenants.services import PermissionService


class Command(BaseCommand):
    help = 'Set up default RBAC system roles for all tenants'

    def add_arguments(self, parser):
        parser.add_argument(
            '--tenant-id',
            type=int,
            help='Set up RBAC for specific tenant ID only'
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Force recreation of system roles even if they exist'
        )

    def handle(self, *args, **options):
        permission_service = PermissionService()
        
        if options['tenant_id']:
            # Set up RBAC for specific tenant
            try:
                tenant = Client.objects.get(id=options['tenant_id'])
                self.setup_tenant_rbac(tenant, permission_service, options['force'])
                self.stdout.write(
                    self.style.SUCCESS(f'Successfully set up RBAC for tenant: {tenant.name}')
                )
            except Client.DoesNotExist:
                self.stdout.write(
                    self.style.ERROR(f'Tenant with ID {options["tenant_id"]} not found')
                )
        else:
            # Set up RBAC for all tenants
            tenants = Client.objects.all()
            self.stdout.write(f'Setting up RBAC for {tenants.count()} tenants...')
            
            for tenant in tenants:
                try:
                    # Skip the public schema
                    if tenant.schema_name == 'public':
                        self.stdout.write(
                            self.style.WARNING(f'Skipping public schema for tenant: {tenant.name}')
                        )
                        continue
                    
                    with schema_context(tenant.schema_name):
                        self.setup_tenant_rbac(tenant, permission_service, options['force'])
                        self.stdout.write(
                            self.style.SUCCESS(f'✓ Set up RBAC for tenant: {tenant.name}')
                        )
                except Exception as e:
                    self.stdout.write(
                        self.style.ERROR(f'✗ Failed to set up RBAC for tenant {tenant.name}: {str(e)}')
                    )
            
            self.stdout.write(
                self.style.SUCCESS('RBAC setup completed!')
            )

    def setup_tenant_rbac(self, tenant, permission_service, force=False):
        """Set up RBAC for a specific tenant."""
        from tenants.models import TenantRole
        
        # Create system roles using the tenant from public schema
        system_roles = self.create_system_roles(tenant)
        
        # Assign basic permissions to roles
        self.assign_basic_permissions(tenant, system_roles, permission_service)
        
        if force:
            self.stdout.write(f'  - Recreated system roles for {tenant.name}')
        else:
            self.stdout.write(f'  - Created system roles for {tenant.name}')

    def create_system_roles(self, tenant):
        """Create default system roles for a tenant."""
        from tenants.models import TenantRole
        
        roles_data = [
            {
                'name': 'admin',
                'description': 'Full administrative access',
                'is_system_role': True
            },
            {
                'name': 'manager',
                'description': 'Manager access with limited admin capabilities',
                'is_system_role': True
            },
            {
                'name': 'user',
                'description': 'Standard user access',
                'is_system_role': True
            }
        ]
        
        created_roles = []
        for role_data in roles_data:
            role, created = TenantRole.objects.get_or_create(
                name=role_data['name'],
                tenant_id=tenant.id,  # Use tenant_id instead of tenant
                defaults=role_data
            )
            created_roles.append(role)
        
        return created_roles

    def assign_basic_permissions(self, tenant, system_roles, permission_service):
        """Assign basic permissions to system roles."""
        from django.contrib.auth.models import Permission
        from django.contrib.contenttypes.models import ContentType
        from tenants.models import TenantUser, TenantRole
        
        # Get content types for our models
        user_content_type = ContentType.objects.get_for_model(TenantUser)
        role_content_type = ContentType.objects.get_for_model(TenantRole)
        
        # Get basic permissions
        user_permissions = Permission.objects.filter(content_type=user_content_type)
        role_permissions = Permission.objects.filter(content_type=role_content_type)
        
        # Assign permissions based on role
        for role in system_roles:
            if role.name == 'admin':
                # Admin gets all permissions
                role.permissions.set(Permission.objects.all())
            elif role.name == 'manager':
                # Manager gets view and change permissions
                manager_permissions = list(user_permissions.filter(
                    codename__in=['view_tenantuser', 'change_tenantuser']
                )) + list(role_permissions.filter(
                    codename__in=['view_tenantrole', 'view_tenantuserrole']
                ))
                role.permissions.set(manager_permissions)
            elif role.name == 'user':
                # User gets basic view permissions
                user_permissions_list = list(user_permissions.filter(
                    codename='view_tenantuser'
                ))
                role.permissions.set(user_permissions_list) 