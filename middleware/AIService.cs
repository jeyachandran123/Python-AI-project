// Add this file to their existing ASP.NET ERP/POS projects
// File: Services/AIService.cs

using System.Net.Http.Json;

namespace YourApp.Services
{
    // ── Response models ─────────────────────────────────────

    public class ProductSuggestion
    {
        public string Product { get; set; } = "";
        public string Reason  { get; set; } = "";
    }

    public class ProductSuggestionsResponse
    {
        public bool   Success { get; set; }
        public SuggestionData Data { get; set; } = new();
    }

    public class SuggestionData
    {
        public List<ProductSuggestion> Suggestions { get; set; } = new();
    }

    public class InventorySuggestion
    {
        public bool   ShouldReorder { get; set; }
        public string Urgency       { get; set; } = "";
        public int    Quantity      { get; set; }
        public string Reason        { get; set; } = "";
    }

    public class InventoryResponse
    {
        public bool               Success { get; set; }
        public InventorySuggestion Data   { get; set; } = new();
    }

    public class InvoiceResponse
    {
        public bool   Success     { get; set; }
        public string InvoiceText { get; set; } = "";
    }

    // ── AI Service ───────────────────────────────────────────

    public class AIService
    {
        private readonly HttpClient _client;
        private const string BaseUrl = "http://localhost:8000";

        public AIService(HttpClient client)
        {
            _client = client;
            _client.BaseAddress = new Uri(BaseUrl);
            _client.Timeout = TimeSpan.FromSeconds(60);
        }

        // POS: Get product suggestions while billing
        public async Task<List<ProductSuggestion>> GetProductSuggestions(
            int customerId,
            List<string> currentCart)
        {
            var response = await _client.PostAsJsonAsync("/api/pos/suggest-products", new
            {
                customer_id  = customerId,
                current_cart = currentCart
            });

            if (!response.IsSuccessStatusCode)
                return new List<ProductSuggestion>();

            var result = await response.Content
                .ReadFromJsonAsync<ProductSuggestionsResponse>();

            return result?.Data?.Suggestions ?? new List<ProductSuggestion>();
        }

        // POS: Auto-generate invoice text
        public async Task<string> GenerateInvoice(
            List<object> items,
            float taxRate,
            string paymentTerms)
        {
            var response = await _client.PostAsJsonAsync("/api/pos/generate-invoice", new
            {
                items,
                tax_rate      = taxRate,
                payment_terms = paymentTerms
            });

            if (!response.IsSuccessStatusCode)
                return "";

            var result = await response.Content.ReadFromJsonAsync<InvoiceResponse>();
            return result?.InvoiceText ?? "";
        }

        // ERP: Get inventory reorder suggestion
        public async Task<InventorySuggestion?> GetInventorySuggestion(int itemId)
        {
            var response = await _client.PostAsJsonAsync("/api/erp/inventory-suggest", new
            {
                item_id = itemId
            });

            if (!response.IsSuccessStatusCode)
                return null;

            var result = await response.Content.ReadFromJsonAsync<InventoryResponse>();
            return result?.Data;
        }

        // ERP: Auto-fill form fields
        public async Task<Dictionary<string, string>> GetAutoFill(
            string formType,
            Dictionary<string, string> partialData)
        {
            var response = await _client.PostAsJsonAsync("/api/erp/autofill", new
            {
                form_type    = formType,
                partial_data = partialData
            });

            if (!response.IsSuccessStatusCode)
                return new Dictionary<string, string>();

            var result = await response.Content
                .ReadFromJsonAsync<Dictionary<string, object>>();

            return result?.GetValueOrDefault("suggestions") as Dictionary<string, string>
                ?? new Dictionary<string, string>();
        }
    }
}

// ── Register in Program.cs ───────────────────────────────
// Add this line to their existing Program.cs:
//
//   builder.Services.AddHttpClient<AIService>();
//
// Then inject AIService in any controller:
//
// public class POSController : Controller
// {
//     private readonly AIService _ai;
//     public POSController(AIService ai) { _ai = ai; }
//
//     public async Task<IActionResult> Billing(int customerId, List<string> cart)
//     {
//         var suggestions = await _ai.GetProductSuggestions(customerId, cart);
//         ViewBag.AISuggestions = suggestions;
//         return View();
//     }
// }
