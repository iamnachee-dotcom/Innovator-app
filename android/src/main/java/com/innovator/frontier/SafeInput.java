package com.innovator.frontier;

import java.util.Locale;

/** Shared input limits to prevent unbounded requests and malformed model URLs. */
public final class SafeInput {
    private SafeInput() {}
    public static boolean validModel(String model) {
        return model != null && model.matches("[A-Za-z0-9][A-Za-z0-9._-]{1,79}");
    }
    public static boolean validAddOnId(String id) {
        return id != null && id.matches("[a-z][a-z0-9-]{1,39}");
    }
    public static String truncate(String s, int chars) {
        if (s == null) return "";
        s = s.trim();
        return s.length() > chars ? s.substring(0, chars) : s;
    }
    public static String friendlyError(int status) {
        if (status == 400) return "The model or request wasn't accepted. Check the model in Settings.";
        if (status == 401 || status == 403) return "Gemini rejected the API key or permissions. Check Settings.";
        if (status == 404) return "That model isn't available for your key. Select another model in Settings.";
        if (status == 429) return "Gemini rate limit or quota reached. Try later or review your quota.";
        if (status >= 500) return "Google's service is temporarily unavailable. Please try again.";
        return String.format(Locale.US,"Gemini request failed (HTTP %d).",status);
    }
}
