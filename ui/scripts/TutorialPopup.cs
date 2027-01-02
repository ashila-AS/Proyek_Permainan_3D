using Godot;

public partial class TutorialPopup : CanvasLayer
{
	public static bool _sudahTampil;

	private const string Cara =
		"Ingat letak tiap koleksi.\nAmbil dan taruh dengan E.\nSalah taruh mengurangi bintang.\n\nWASD jalan · Mouse melihat · Esc jeda";
	private const string Info =
		"Level 1 · Galeri Lukisan\n3 koleksi, tanpa batas waktu\n\nLevel 2 · Hall Fosil\n5 koleksi, hafalkan 10 detik, patroli 45 detik\n\nLevel 3 · Ruang Harta\n7 koleksi, hafalkan 15 detik, patroli 60 detik";

	public override async void _Ready()
	{
		ProcessMode = ProcessModeEnum.Always;
		Layer = 15;

		var akar = GetNode<Control>("Control");
		var tengah = GetNode<Control>("Control/CenterContainer");
		akar.Visible = false;
		if (_sudahTampil) return;
		_sudahTampil = true;

		var judul = GetNode<Label>("%Judul");
		var teks = GetNode<Label>("%Tutorial");
		var sebelum = GetNode<Button>("%SebelumButton");
		var lanjut = GetNode<Button>("%LanjutButton");
		var mouse = Input.MouseModeEnum.Captured;
		int halaman = 1;

		void Isi()
		{
			judul.Text = halaman == 1 ? "CARA BERMAIN" : "INFORMASI LEVEL";
			teks.Text = halaman == 1 ? Cara : Info;
			sebelum.Visible = halaman == 2;
			lanjut.Text = halaman == 1 ? "Next" : "Lanjut Main";
		}

		sebelum.Pressed += () => { halaman = 1; Isi(); };
		lanjut.Pressed += () =>
		{
			if (halaman == 1) { halaman = 2; Isi(); return; }
			GetTree().Paused = false;
			Input.MouseMode = mouse;
			akar.Visible = false;
		};

		await ToSignal(GetTree().CreateTimer(2.5, false), SceneTreeTimer.SignalName.Timeout);

		mouse = Input.MouseMode;
		Input.MouseMode = Input.MouseModeEnum.Visible;
		GetTree().Paused = true;
		Isi();

		akar.Visible = true;
		akar.Modulate = new Color(1, 1, 1, 0);
		tengah.PivotOffset = GetViewport().GetVisibleRect().Size / 2;
		tengah.Scale = Vector2.One * 0.92f;

		var masuk = CreateTween().SetParallel();
		masuk.TweenProperty(akar, "modulate:a", 1.0f, 0.35);
		masuk.TweenProperty(tengah, "scale", Vector2.One, 0.35)
			.SetTrans(Tween.TransitionType.Back).SetEase(Tween.EaseType.Out);
	}
}
