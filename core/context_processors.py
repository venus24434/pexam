from .models import SystemConfiguration

def system_config(request):
    """Add system configuration to all templates"""
    config = SystemConfiguration.objects.first()
    if not config:
        config = SystemConfiguration.objects.create()
    
    return {
        'config': config
    }