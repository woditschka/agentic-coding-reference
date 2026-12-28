package bookstore.web.catalog;

import bookstore.web.catalog.client.CatalogClient;
import java.util.List;
import org.springframework.resilience.InvocationRejectedException;
import org.springframework.stereotype.Service;

/** The catalog as the rest of the application sees it; the transport stays inside the module. */
@Service
public class CatalogService {

  private final CatalogClient client;

  CatalogService(CatalogClient client) {
    this.client = client;
  }

  public List<Book> books() {
    try {
      return client.fetchBooks();
    } catch (InvocationRejectedException e) {
      // The adapter's limit rejects the call before the adapter runs, so the
      // rejection becomes the domain failure here.
      throw new CatalogUnavailable(e);
    }
  }
}
