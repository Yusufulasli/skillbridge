from .matching import visible_listings
from .models import DataSource


def sample_data(request):
    """Show the "Sample data" label while the site shows a sample listing, or shows no listing at all."""
    visible = visible_listings()
    return {
        "ornek_veri_var": visible.filter(data_source=DataSource.SAMPLE).exists() or not visible.exists()
    }
