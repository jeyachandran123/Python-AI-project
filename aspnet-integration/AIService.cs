using System.Net.Http.Headers;
using System.Net.Http.Json;
using Microsoft.Extensions.Configuration;

namespace YourApp.Services;

public record AIResponse(string Status, string Suggestion, string Source);
public record InventoryAIResponse(string Status, string Suggestion, string Source, int Item_Count);
public record HealthResponse(string Status, object Services, string Ollama_Model);

public class AIService
{
    private readonly HttpClient _client;
    private readonly string _baseUrl;

    public AIService(HttpClient client, IConfiguration config)
    {
        _client = client;
        _baseUrl = config["AIService:BaseUrl"] ?? "http://localhost:8000";

        var apiKey = config["AIService:ApiKey"];
        if (!string.IsNullOrWhiteSpace(apiKey))
        {
            _client.DefaultRequestHeaders.Add("X-API-Key", apiKey);
        }

        _client.DefaultRequestHeaders.Accept.Add(
            new MediaTypeWithQualityHeaderValue("application/json")
        );
    }

    public async Task<string> GetProductSuggestions(int customerId, List<int> cartItems)
    {
        var payload = new { customer_id = customerId, current_cart = cartItems };
        var response = await _client.PostAsJsonAsync(
            $"{_baseUrl}/api/v1/pos/product-suggestions/suggest",
            payload
        );

        if (!response.IsSuccessStatusCode)
            return "AI suggestions unavailable";

        var result = await response.Content.ReadFromJsonAsync<AIResponse>();
        return result?.Suggestion ?? "No suggestions available";
    }

    public async Task<string> AutoFillForm(
        string formType,
        Dictionary<string, object> partialData
    )
    {
        var payload = new { form_type = formType, partial_data = partialData };
        var response = await _client.PostAsJsonAsync(
            $"{_baseUrl}/api/v1/pos/autofill/fill",
            payload
        );

        if (!response.IsSuccessStatusCode)
            return "{}";

        var result = await response.Content.ReadFromJsonAsync<AIResponse>();
        return result?.Suggestion ?? "{}";
    }

    public async Task<string> GetInventorySuggestions(int threshold = 20, string? category = null)
    {
        var payload = new { threshold, category };
        var response = await _client.PostAsJsonAsync(
            $"{_baseUrl}/api/v1/erp/inventory/suggest-reorder",
            payload
        );

        if (!response.IsSuccessStatusCode)
            return "Inventory AI unavailable";

        var result = await response.Content.ReadFromJsonAsync<InventoryAIResponse>();
        return result?.Suggestion ?? "Stock levels are healthy";
    }

    public async Task<string> GenerateInvoiceContent(int orderId)
    {
        var payload = new { order_id = orderId };
        var response = await _client.PostAsJsonAsync(
            $"{_baseUrl}/api/v1/erp/invoice/generate",
            payload
        );

        if (!response.IsSuccessStatusCode)
            return string.Empty;

        var result = await response.Content.ReadFromJsonAsync<AIResponse>();
        return result?.Suggestion ?? string.Empty;
    }

    public async Task<string> GetSalesForecast(string period = "next_month", string? category = null)
    {
        var payload = new { period, category };
        var response = await _client.PostAsJsonAsync(
            $"{_baseUrl}/api/v1/erp/sales-forecast/predict",
            payload
        );

        if (!response.IsSuccessStatusCode)
            return "Forecast unavailable";

        var result = await response.Content.ReadFromJsonAsync<AIResponse>();
        return result?.Suggestion ?? "No forecast available";
    }

    public async Task<bool> IsAIAvailable()
    {
        try
        {
            var response = await _client.GetAsync($"{_baseUrl}/api/v1/health/ping");
            return response.IsSuccessStatusCode;
        }
        catch
        {
            return false;
        }
    }
}
