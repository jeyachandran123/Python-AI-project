using System.Net.Http;
using System.Net.Http.Json;
using System.Threading.Tasks;
using System.Collections.Generic;

namespace YourApp.Services
{
    // ─────────────────────────────────────────
    // Response Models
    // ─────────────────────────────────────────

    public record ProductSuggestResponse(string Suggestions, string Source);
    public record AutoFillResponse(string Autofill, string Source);
    public record InventoryResponse(string ReorderSuggestions, int ItemCount, string Source);
    public record InvoiceResponse(string InvoiceContent, int OrderId, string Source);
    public record ForecastResponse(string Forecast, string Source);
    public record HealthResponse(string Status, object Services, string OllamaModel);

    // ─────────────────────────────────────────
    // AI Service
    // ─────────────────────────────────────────

    public class AIService
    {
        private readonly HttpClient _client;
        private readonly string _baseUrl;

        // apiKey must match API_KEY in the middleware's .env file and is
        // sent as the X-API-Key header on every /pos and /erp request.
        public AIService(HttpClient client, string apiKey, string baseUrl = "http://localhost:8000")
        {
            _client = client;
            _baseUrl = baseUrl;
            _client.DefaultRequestHeaders.Remove("X-API-Key");
            _client.DefaultRequestHeaders.Add("X-API-Key", apiKey);
        }

        // ── POS: Suggest products during billing ──
        public async Task<string> GetProductSuggestions(int customerId, List<int> cartItems)
        {
            var payload = new
            {
                customer_id = customerId,
                current_cart = cartItems
            };

            var response = await _client.PostAsJsonAsync($"{_baseUrl}/pos/product-suggestions/suggest", payload);

            if (!response.IsSuccessStatusCode)
                return "AI suggestions unavailable";

            var result = await response.Content.ReadFromJsonAsync<ProductSuggestResponse>();
            return result?.Suggestions ?? "No suggestions available";
        }

        // ── POS: Auto-fill form fields ──
        public async Task<string> AutoFillForm(string formType, Dictionary<string, object> partialData)
        {
            var payload = new
            {
                form_type = formType,
                partial_data = partialData
            };

            var response = await _client.PostAsJsonAsync($"{_baseUrl}/pos/autofill/fill", payload);

            if (!response.IsSuccessStatusCode)
                return "{}";

            var result = await response.Content.ReadFromJsonAsync<AutoFillResponse>();
            return result?.Autofill ?? "{}";
        }

        // ── ERP: Get inventory reorder suggestions ──
        public async Task<string> GetInventorySuggestions(int threshold = 20, string category = null)
        {
            var payload = new
            {
                threshold,
                category
            };

            var response = await _client.PostAsJsonAsync($"{_baseUrl}/erp/inventory/suggest-reorder", payload);

            if (!response.IsSuccessStatusCode)
                return "Inventory AI unavailable";

            var result = await response.Content.ReadFromJsonAsync<InventoryResponse>();
            return result?.ReorderSuggestions ?? "Stock levels are healthy";
        }

        // ── ERP: Auto-generate invoice content ──
        public async Task<string> GenerateInvoiceContent(int orderId)
        {
            var payload = new { order_id = orderId };

            var response = await _client.PostAsJsonAsync($"{_baseUrl}/erp/invoice/generate", payload);

            if (!response.IsSuccessStatusCode)
                return string.Empty;

            var result = await response.Content.ReadFromJsonAsync<InvoiceResponse>();
            return result?.InvoiceContent ?? string.Empty;
        }

        // ── ERP: Sales forecast ──
        public async Task<string> GetSalesForecast(string period = "next_month", string category = null)
        {
            var payload = new { period, category };

            var response = await _client.PostAsJsonAsync($"{_baseUrl}/erp/sales-forecast/predict", payload);

            if (!response.IsSuccessStatusCode)
                return "Forecast unavailable";

            var result = await response.Content.ReadFromJsonAsync<ForecastResponse>();
            return result?.Forecast ?? "No forecast available";
        }

        // ── Health check ──
        public async Task<bool> IsAIAvailable()
        {
            try
            {
                var response = await _client.GetAsync($"{_baseUrl}/health/ping");
                return response.IsSuccessStatusCode;
            }
            catch
            {
                return false;
            }
        }
    }
}

/*
─────────────────────────────────────────
HOW TO USE IN ASP.NET

1. Register in Program.cs (reads API_KEY from appsettings.json / config):
   builder.Services.AddHttpClient<AIService>();
   builder.Services.AddScoped<AIService>(sp =>
       new AIService(
           sp.GetRequiredService<HttpClient>(),
           apiKey: builder.Configuration["AIMiddleware:ApiKey"],
           baseUrl: builder.Configuration["AIMiddleware:BaseUrl"] ?? "http://localhost:8000"));

2. Use in any Controller or Razor Page:

   public class POSController : Controller
   {
       private readonly AIService _ai;
       public POSController(AIService ai) { _ai = ai; }

       public async Task<IActionResult> Billing(int customerId, List<int> cartItems)
       {
           var suggestions = await _ai.GetProductSuggestions(customerId, cartItems);
           ViewBag.AISuggestions = suggestions;
           return View();
       }
   }

   public class ERPController : Controller
   {
       private readonly AIService _ai;
       public ERPController(AIService ai) { _ai = ai; }

       public async Task<IActionResult> Inventory()
       {
           var suggestions = await _ai.GetInventorySuggestions(threshold: 20);
           ViewBag.AIReorderSuggestions = suggestions;
           return View();
       }
   }
─────────────────────────────────────────
*/
