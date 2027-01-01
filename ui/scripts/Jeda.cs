using Godot;

public partial class Jeda : CanvasLayer
{
	private Input.MouseModeEnum _mouse;

	public override void _Ready()
	{
		ProcessMode = ProcessModeEnum.Always;
		Layer = 10;
		GetNode<Control>("Control").Visible = false;

		GetNode<Button>("%LanjutButton").Pressed += () => Atur(false);
		GetNode<Button>("%UlangiButton").Pressed += () =>
		{
			Atur(false);
			GetTree().ReloadCurrentScene();
		};
		GetNode<Button>("%MenuButton").Pressed += () =>
		{
			Atur(false);
			Input.MouseMode = Input.MouseModeEnum.Visible;
			GetNode<Transisi>("/root/Transisi").PindahKe("res://ui/scene/MainMenu.tscn");
		};

		var suara = GetNodeOrNull<Button>("%SuaraButton");
		if (suara == null) return;

		int master = AudioServer.GetBusIndex("Master");
		void Perbarui() => suara.Text = AudioServer.IsBusMute(master) ? "SUARA: MATI" : "SUARA: NYALA";
		Perbarui();
		suara.Pressed += () =>
		{
			AudioServer.SetBusMute(master, !AudioServer.IsBusMute(master));
			Perbarui();
		};
	}

	public override void _UnhandledInput(InputEvent e)
	{
		if (!e.IsActionPressed("ui_cancel")) return; // Esc

		// jangan buka jeda saat layar hasil sedang tampil
		if (GetTree().Paused && !GetNode<Control>("Control").Visible) return;

		Atur(!GetTree().Paused);
		GetViewport().SetInputAsHandled();
	}

	private void Atur(bool jeda)
	{
		if (jeda) _mouse = Input.MouseMode;
		Input.MouseMode = jeda ? Input.MouseModeEnum.Visible : _mouse;
		GetTree().Paused = jeda;
		GetNode<Control>("Control").Visible = jeda;
	}
}
