using Godot;

public partial class Transisi : CanvasLayer
{
	public async void PindahKe(string path)
	{
		var hitam = GetNode<ColorRect>("ColorRect");
		hitam.MouseFilter = Control.MouseFilterEnum.Stop;

		var keluar = CreateTween();
		keluar.TweenProperty(hitam, "modulate:a", 1.0f, 0.3);
		await ToSignal(keluar, Tween.SignalName.Finished);

		GetTree().ChangeSceneToFile(path);

		var masuk = CreateTween();
		masuk.TweenProperty(hitam, "modulate:a", 0.0f, 0.3);
		await ToSignal(masuk, Tween.SignalName.Finished);

		hitam.MouseFilter = Control.MouseFilterEnum.Ignore;
	}
}
