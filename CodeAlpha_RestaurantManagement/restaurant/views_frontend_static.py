"""Static files serving for development"""
import os
from django.conf import settings
from django.http import HttpResponse, Http404
from django.contrib.staticfiles import finders

def static_serve(request):
    """Serve static files in development"""
    # Serve CSS files
    if request.path.startswith('/static/css/') and request.path.endswith('.css'):
        file_path = request.path[7:]  # Remove '/static/' prefix
        for finder in finders:
            result = finder.find(file_path)
            if result:
                with open(result.path, 'rb') as f:
                    return HttpResponse(f.read(), content_type='text/css')
        raise Http404(f"CSS file not found: {file_path}")
    
    # Serve JS files
    elif request.path.startswith('/static/js/') and request.path.endswith('.js'):
        file_path = request.path[7:]  # Remove '/static/' prefix
        for finder in finders:
            result = finder.find(file_path)
            if result:
                with open(result.path, 'rb') as f:
                    return HttpResponse(f.read(), content_type='application/javascript')
        raise Http404(f"JS file not found: {file_path}")
    
    # Serve images
    elif request.path.startswith('/static/') and any(request.path.endswith(ext) for ext in ['.png', '.jpg', '.jpeg', '.gif', '.ico']):
        file_path = request.path[7:]  # Remove '/static/' prefix
        content_type = 'image/' + request.path.split('.')[-1]
        for finder in finders:
            result = finder.find(file_path)
            if result:
                with open(result.path, 'rb') as f:
                    return HttpResponse(f.read(), content_type=content_type)
        raise Http404(f"Image file not found: {file_path}")
    
    raise Http404("File not found")
