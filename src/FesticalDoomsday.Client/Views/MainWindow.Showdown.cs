using System.Text.Json;
using Avalonia.Interactivity;
using FesticalDoomsday.Client.Services;

namespace FesticalDoomsday.Client.Views;

public partial class MainWindow
{
    private bool _showdownAutoEnabled;

    private void SetAutoShowdown(bool enabled)
    {
        _showdownAutoEnabled = enabled;
        try
        {
            EnsureBridge();
        }
        catch (Exception ex)
        {
            AddLog(Localizer.Instance.Format("TextStartSharedBackend", ex.Message), "error");
            return;
        }

        TrySendToBackend(null, new
        {
            action = "showdown_auto_set",
            enabled
        });
        SetStatus(Localizer.Instance.Format("TextAutoShowdownSet",
                Localizer.Instance[enabled ? "CommonEnabled" : "CommonDisabled"]),
            enabled ? "success" : "info");
    }

    private void EnableAutoShowdownMenu_Click(object? sender, RoutedEventArgs e) => SetAutoShowdown(true);
    private void DisableAutoShowdownMenu_Click(object? sender, RoutedEventArgs e) => SetAutoShowdown(false);

    private void RunShowdownSelectedMenu_Click(object? sender, RoutedEventArgs e)
    {
        var selected = GetSelectedAccounts();
        if (selected.Count == 0)
            return;

        try
        {
            EnsureBridge();
        }
        catch (Exception ex)
        {
            AddLog(Localizer.Instance.Format("TextStartSharedBackend", ex.Message), "error");
            return;
        }

        foreach (var account in selected)
        {
            TrySendToBackend(account, new
            {
                action = "showdown_run",
                account = account.CapturePath
            });
        }
        SetStatus(Localizer.Instance.Format("TextShowdownRunSelected", selected.Count), "info");
    }

    private bool HandleShowdownBackendEvent(string? type, JsonElement message)
    {
        if (type == "showdown_state")
        {
            _showdownAutoEnabled =
                message.TryGetProperty("enabled", out var enabledEl) &&
                enabledEl.ValueKind == JsonValueKind.True;
            var state = GetString(message, "state") ?? string.Empty;
            if (state == "off")
                AddLog(Localizer.Instance["AutoShowdownOff"]);
            else if (state == "waiting")
                AddLog(Localizer.Instance["AutoShowdownOn"], "success");
            else if (state == "completed")
            {
                AddLog(Localizer.Instance.Format("ShowdownPassDone",
                    GetNumber(message, "acted_accounts"),
                    GetNumber(message, "total_actions"),
                    GetNumber(message, "skipped_accounts"),
                    GetNumber(message, "failed_accounts")));
            }
            return true;
        }
        return false;
    }
}