from django.core.paginator import Paginator


def paginate(request, queryset, per_page=10):
    """Split a list into pages. Reads ?page= from the address bar."""
    paginator = Paginator(queryset, per_page)
    return paginator.get_page(request.GET.get('page'))
