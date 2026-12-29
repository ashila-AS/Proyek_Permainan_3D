using Godot;

public partial class BackButton : TombolAnimasi
{
	public override void _Ready()
	{
		base._Ready();

		Pressed += () =>
			GetNode<Transisi>("/root/Transisi")
				.PindahKe("res://ui/scene/MainMenu.tscn");
	}
}
