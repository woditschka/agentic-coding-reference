package bookstore.web.books;

import static org.assertj.core.api.Assertions.assertThat;

import bookstore.web.catalog.Book;
import bookstore.web.catalog.CatalogService;
import bookstore.web.catalog.CatalogUnavailable;
import bookstore.web.catalog.client.CatalogClient;
import java.util.List;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.context.annotation.Import;
import org.springframework.test.web.servlet.assertj.MockMvcTester;

/** The page over the real catalog service; only the transport behind its port is a fake. */
@WebMvcTest(BookController.class)
@Import({CatalogService.class, BookPageTest.FakeCatalogClient.class})
class BookPageTest {

  private static final Book A_BOOK =
      new Book("AI Engineering", "Building Applications with Foundation Models");
  private static final Book ANOTHER_BOOK =
      new Book("Site Reliability Engineering", "How Google Runs Production Systems");

  @Autowired private MockMvcTester mvc;

  @Autowired private FakeCatalogClient backend;

  @Test
  void thePageShouldListEveryBookTheCatalogReturns() {
    backend.answersWith(A_BOOK, ANOTHER_BOOK);

    assertThat(mvc.get().uri("/"))
        .hasStatusOk()
        .bodyText()
        .contains(A_BOOK.title(), A_BOOK.subtitle(), ANOTHER_BOOK.title(), ANOTHER_BOOK.subtitle());
  }

  @Test
  void thePageShouldSayTheCatalogIsUnavailableInsteadOfFailing() {
    backend.doesNotAnswer();

    assertThat(mvc.get().uri("/")).hasStatusOk().bodyText().contains("unavailable");
  }

  /** Stands in for the gRPC backend. Every test states its answer first. */
  static class FakeCatalogClient implements CatalogClient {

    private List<Book> books;

    void answersWith(Book... answer) {
      books = List.of(answer);
    }

    void doesNotAnswer() {
      books = null;
    }

    @Override
    public List<Book> fetchBooks() {
      if (books == null) {
        throw new CatalogUnavailable(new IllegalStateException("no answer"));
      }
      return books;
    }
  }
}
