using Godot;

public partial class MainMenu : Node
{
	private const string Isi = "ColorRect/Panel/MarginContainer/VBoxContainer/";

	public override void _Ready()
	{
		var musik = GetNode<Musik>("/root/Musik");
		var transisi = GetNode<Transisi>("/root/Transisi");
		musik.Mainkan(musik.LaguMenu);
		
		GetNode<Button>(Isi + "StartButton").Pressed += () =>
			transisi.PindahKe("res://gameplay/Main.tscn");

		GetNode<Button>(Isi + "GuideButton").Pressed += () =>
			transisi.PindahKe("res://ui/scene/Guide.tscn");

		GetNode<Button>(Isi + "AboutButton").Pressed += () =>
			transisi.PindahKe("res://ui/scene/About.tscn");

		GetNode<Button>(Isi + "ExitButton").Pressed += () => GetTree().Quit();
	}
}
