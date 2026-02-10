from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse, HttpResponseBadRequest
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.views import View
from django.core.validators import URLValidator
from django.core.exceptions import ValidationError
from django.utils.decorators import method_decorator
from django.utils import timezone
from django.db.models import Sum, Count, Avg
from .models import URL
import json
import re


def home(request):
    """Homepage with URL shortener interface"""
    return render(request, 'shortener/index.html')


@method_decorator(csrf_exempt, name='dispatch')
class CreateShortURLView(View):
    """API endpoint to create short URLs"""

    def post(self, request):
        try:
            data = json.loads(request.body)
            original_url = data.get('url', '').strip()
            custom_code = data.get('customCode', '').strip()

            if not original_url:
                return JsonResponse({
                    'error': 'URL is required',
                    'message': 'Please provide a valid URL to shorten'
                }, status=400)

            # Validate URL
            validator = URLValidator()
            try:
                validator(original_url)
            except ValidationError:
                return JsonResponse({
                    'error': 'Invalid URL format',
                    'message': 'Please provide a valid HTTP or HTTPS URL'
                }, status=400)

            # Handle custom code
            if custom_code:
                # Validate custom code
                if len(custom_code) < 3 or len(custom_code) > 20:
                    return JsonResponse({
                        'error': 'Invalid custom code',
                        'message': 'Custom code must be between 3 and 20 characters'
                    }, status=400)

                if not re.match(r'^[a-zA-Z0-9_-]+$', custom_code):
                    return JsonResponse({
                        'error': 'Invalid custom code',
                        'message': 'Custom code can only contain letters, numbers, hyphens, and underscores'
                    }, status=400)

                # Check if custom code exists
                if URL.objects.filter(short_code=custom_code).exists():
                    return JsonResponse({
                        'error': 'Custom code already exists',
                        'message': 'This custom code is already taken. Please choose another one.'
                    }, status=409)

                url_obj = URL.objects.create(
                    original_url=original_url,
                    short_code=custom_code
                )
            else:
                url_obj = URL.objects.create(original_url=original_url)

            return JsonResponse({
                'success': True,
                'data': {
                    'id': url_obj.id,
                    'originalUrl': url_obj.original_url,
                    'shortCode': url_obj.short_code,
                    'shortUrl': f"http://{request.get_host()}/{url_obj.short_code}",
                    'createdAt': url_obj.created_at.isoformat(),
                    'clickCount': url_obj.click_count
                },
                'message': 'URL shortened successfully'
            }, status=201)

        except json.JSONDecodeError:
            return JsonResponse({
                'error': 'Invalid JSON',
                'message': 'Please provide valid JSON data'
            }, status=400)
        except Exception as e:
            return JsonResponse({
                'error': 'Internal server error',
                'message': 'Failed to create short URL'
            }, status=500)


def redirect_url(request, short_code):
    """Redirect to original URL and increment click count"""
    url_obj = get_object_or_404(URL, short_code=short_code, is_active=True)
    url_obj.increment_click_count()
    return redirect(url_obj.original_url)


class URLListView(View):
    """API endpoint to list all URLs"""

    def get(self, request):
        urls = URL.objects.all()

        url_list = []
        for url in urls:
            url_list.append({
                'id': url.id,
                'originalUrl': url.original_url,
                'shortCode': url.short_code,
                'shortUrl': f"http://{request.get_host()}/{url.short_code}",
                'createdAt': url.created_at.isoformat(),
                'clickCount': url.click_count,
                'isActive': url.is_active
            })

        return JsonResponse({
            'success': True,
            'data': url_list,
            'count': len(url_list)
        })


class URLDetailView(View):
    """API endpoint to get URL details"""

    def get(self, request, short_code):
        try:
            url_obj = get_object_or_404(URL, short_code=short_code)

            return JsonResponse({
                'success': True,
                'data': {
                    'id': url_obj.id,
                    'originalUrl': url_obj.original_url,
                    'shortCode': url_obj.short_code,
                    'shortUrl': f"http://{request.get_host()}/{url_obj.short_code}",
                    'createdAt': url_obj.created_at.isoformat(),
                    'clickCount': url_obj.click_count,
                    'isActive': url_obj.is_active
                }
            })
        except Exception as e:
            return JsonResponse({
                'error': 'URL not found',
                'message': 'The requested short URL does not exist'
            }, status=404)


class StatsView(View):
    """API endpoint to get statistics"""

    def get(self, request):
        try:
            stats = URL.objects.aggregate(
                total_urls=Count('id'),
                total_clicks=Sum('click_count'),
                avg_clicks=Avg('click_count')
            )

            return JsonResponse({
                'success': True,
                'data': {
                    'totalUrls': stats['total_urls'] or 0,
                    'totalClicks': stats['total_clicks'] or 0,
                    'averageClicksPerUrl': round(stats['avg_clicks'] or 0, 2)
                }
            })
        except Exception as e:
            return JsonResponse({
                'error': 'Internal server error',
                'message': 'Failed to fetch statistics'
            }, status=500)


def health_check(request):
    """Health check endpoint"""
    return JsonResponse({
        'status': 'OK',
        'message': 'URL Shortener API is running',
        'timestamp': timezone.now().isoformat()
    })
