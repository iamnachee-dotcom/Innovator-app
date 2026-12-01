package com.innovator.frontier;
import org.junit.Test;
import static org.junit.Assert.*;
public class SafeInputTest {
    @Test public void modelNamesAreRestricted(){assertTrue(SafeInput.validModel("gemini-2.5-flash"));assertFalse(SafeInput.validModel("../bad"));assertFalse(SafeInput.validModel("bad?key=secret"));}
    @Test public void addOnIdsAreRestricted(){assertTrue(SafeInput.validAddOnId("focus-friendly"));assertFalse(SafeInput.validAddOnId("../../script"));}
    @Test public void truncateIsBounded(){assertEquals("abc",SafeInput.truncate(" abc ",5));assertEquals("ab",SafeInput.truncate("abcdefgh",2));}
    @Test public void statusErrorsDoNotLeakApiResponse(){assertTrue(SafeInput.friendlyError(401).contains("API key"));assertTrue(SafeInput.friendlyError(429).contains("quota"));}
    @Test public void htmlEscapesUserText(){assertEquals("&lt;script&gt;&amp;",HtmlPrototype.escape("<script>&"));}
    @Test public void htmlPrototypeIsOfflineAndHasCrud(){String page=HtmlPrototype.generate("Test <app>","Name, Category");assertTrue(page.contains("&lt;app&gt;"));assertTrue(page.contains("localStorage"));assertTrue(page.contains("Delete all records"));assertFalse(page.contains("<app>"));}
    @Test(expected=IllegalArgumentException.class) public void requiresFields(){HtmlPrototype.generate("Test"," , ");}
}
