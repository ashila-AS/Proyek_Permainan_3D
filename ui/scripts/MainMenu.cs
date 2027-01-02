using Godot;

public partial class MainMenu : Node
{
	private const string Isi = "ColorRect/Panel/MarginContainer/VBoxContainer/";

	// letak pintu gedung di dunia 3D
	[Export]
	public Vector3 Pintu = new Vector3(4.5f, -0.5f, 1.95f);

	[Export]
	public float LamaZoom = 2.2f;

	private Camera3D _kamera;
	private Vector3 _awal;
	private Vector3 _akhir;
	private Quaternion _arahAwal;
	private Quaternion _arahAkhir;
	private bool _mulai;

	public override void _Ready()
	{
		var musik = GetNode<Musik>("/root/Musik");
		var transisi = GetNode<Transisi>("/root/Transisi");
		musik.Mainkan(musik.LaguMenu);

		// kursor mungkin masih terkunci setelah bermain
		Input.MouseMode = Input.MouseModeEnum.Visible;

		_kamera = GetNode<Camera3D>("Node3D/Node3D/Camera3D");

		GetNode<Button>(Isi + "StartButton").Pressed += Mulai;

		GetNode<Button>(Isi + "GuideButton").Pressed += () =>
			transisi.PindahKe("res://ui/scene/Guide.tscn");

		GetNode<Button>(Isi + "AboutButton").Pressed += () =>
			transisi.PindahKe("res://ui/scene/About.tscn");

		// konfirmasi keluar, dipakai kalau node KonfirmasiKeluar ada
		var konfirmasi = GetNodeOrNull<ConfirmationDialog>("KonfirmasiKeluar");

		if (konfirmasi != null)
		{
			konfirmasi.Confirmed += () => GetTree().Quit();
		}

		GetNode<Button>(Isi + "ExitButton").Pressed += () =>
		{
			if (konfirmasi != null)
			{
				konfirmasi.PopupCentered(new Vector2I(420, 160));
			}
			else
			{
				GetTree().Quit();
			}
		};
	}

	private async void Mulai()
	{
		if (_mulai)
		{
			return;
		}

		_mulai = true;

		// permainan baru
		TutorialPopup._sudahTampil = false;
		Interaksi.TotalSalah = 0;
		Interaksi.TotalDetik = 0;
		GetNode<Musik>("/root/Musik").Hentikan();

		// samakan posisi kamera dengan tampilan yang sedang terlihat
		_awal = _kamera.GlobalPosition
			+ _kamera.GlobalBasis.X * _kamera.HOffset;
		_kamera.HOffset = 0;
		_kamera.GlobalPosition = _awal;

		_akhir = Pintu.Lerp(_awal, 0.1f);
		_arahAwal = _kamera.GlobalBasis.GetRotationQuaternion();
		_arahAkhir = Basis.LookingAt(Pintu - _awal).GetRotationQuaternion();

		var panel = GetNode<Control>("ColorRect/Panel");

		Tween pudar = CreateTween();
		pudar.TweenProperty(panel, "modulate:a", 0.0f, 0.5f);

		Tween zoom = CreateTween();
		zoom.SetTrans(Tween.TransitionType.Sine);
		zoom.SetEase(Tween.EaseType.InOut);
		zoom.TweenMethod(
			Callable.From<float>(GerakKamera),
			0.0f,
			1.0f,
			LamaZoom
		);

		await ToSignal(zoom, Tween.SignalName.Finished);

		GetNode<Transisi>("/root/Transisi")
			.PindahKe("res://gameplay/Game.tscn");
	}

	private void GerakKamera(float t)
	{
		_kamera.GlobalPosition = _awal.Lerp(_akhir, t);

		// kamera lebih dulu menoleh ke pintu, baru mendekat
		float putar = Mathf.Min(t * 1.5f, 1.0f);
		_kamera.GlobalBasis = new Basis(_arahAwal.Slerp(_arahAkhir, putar));
	}

	private async void Mulai()
	{
		if (_mulai)
		{
			return;
		}

		_mulai = true;

		// samakan posisi kamera dengan tampilan yang sedang terlihat
		_awal = _kamera.GlobalPosition
			+ _kamera.GlobalBasis.X * _kamera.HOffset;
		_kamera.HOffset = 0;
		_kamera.GlobalPosition = _awal;

		_akhir = Pintu.Lerp(_awal, 0.1f);
		_arahAwal = _kamera.GlobalBasis.GetRotationQuaternion();
		_arahAkhir = Basis.LookingAt(Pintu - _awal).GetRotationQuaternion();

		var panel = GetNode<Control>("ColorRect/Panel");

		Tween pudar = CreateTween();
		pudar.TweenProperty(panel, "modulate:a", 0.0f, 0.5f);

		Tween zoom = CreateTween();
		zoom.SetTrans(Tween.TransitionType.Sine);
		zoom.SetEase(Tween.EaseType.InOut);
		zoom.TweenMethod(
			Callable.From<float>(GerakKamera),
			0.0f,
			1.0f,
			LamaZoom
		);

		await ToSignal(zoom, Tween.SignalName.Finished);

		GetNode<Transisi>("/root/Transisi")
			.PindahKe("res://gameplay/Game.tscn");
	}

	private void GerakKamera(float t)
	{
		_kamera.GlobalPosition = _awal.Lerp(_akhir, t);

		// kamera lebih dulu menoleh ke pintu, baru mendekat
		float putar = Mathf.Min(t * 1.5f, 1.0f);
		_kamera.GlobalBasis = new Basis(_arahAwal.Slerp(_arahAkhir, putar));
	}
}