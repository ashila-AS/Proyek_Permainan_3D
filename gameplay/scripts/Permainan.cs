using Godot;

public partial class Permainan : Node3D
{
	private Node3D _ruang;
	private Player _pemain;
	private ColorRect _hitam;
	private string _nama = "";
	private bool _pindah;

	public override void _Ready()
	{
		var lapisan = new CanvasLayer();
		lapisan.Layer = 10;
		AddChild(lapisan);

		_hitam = new ColorRect();
		_hitam.Color = Colors.Black;
		_hitam.MouseFilter = Control.MouseFilterEnum.Ignore;
		lapisan.AddChild(_hitam);
		_hitam.SetAnchorsAndOffsetsPreset(Control.LayoutPreset.FullRect);

		Muat("Lobi", "");
	}

	public override void _Process(double delta)
	{
		// pengaman kalau pemain sampai jatuh
		if (_pemain != null && _pemain.GlobalPosition.Y < -1)
		{
			_pemain.GlobalPosition = new Vector3(0, 0.2f, 0);
			_pemain.Velocity = Vector3.Zero;
		}
	}

	private void Pindah(string tujuan)
	{
		if (_pindah)
		{
			return;
		}

		_pindah = true;
		_pemain.SetDeferred(Node.PropertyName.ProcessMode, (int)ProcessModeEnum.Disabled);

		Tween pudar = CreateTween();
		pudar.TweenProperty(_hitam, "modulate:a", 1.0f, 0.4f);
		pudar.TweenCallback(Callable.From(() => Muat(tujuan, _nama)));
	}

	private void Muat(string tujuan, string asal)
	{
		if (_ruang != null)
		{
			RemoveChild(_ruang);
			_ruang.QueueFree();
			RemoveChild(_pemain);
			_pemain.QueueFree();
		}

		_nama = tujuan;

		_ruang = GD.Load<PackedScene>("res://world/" + tujuan + ".tscn").Instantiate<Node3D>();
		AddChild(_ruang);

		_pemain = GD.Load<PackedScene>("res://world/Player.tscn").Instantiate<Player>();
		Tempatkan(tujuan, asal);
		AddChild(_pemain);

		var interaksi = _pemain.GetNode<Interaksi>("Interaksi");
		interaksi.LevelGagal += () => Muat(tujuan, "");
		interaksi.LevelKeluar += () => Pindah("Aula");

		SiapkanPintu(tujuan);

		_pindah = false;

		Tween terang = CreateTween();
		terang.TweenProperty(_hitam, "modulate:a", 0.0f, 0.4f);
	}

	private void Tempatkan(string tujuan, string asal)
	{
		Vector3 posisi = new Vector3(0, 0.1f, 4);
		float arah = 0;

		var titik = _ruang.GetNodeOrNull<Node3D>("TitikMuncul");

		if (titik != null)
		{
			posisi = titik.Position;
		}

		if (tujuan == "Level1" && asal == "Aula")
		{
			posisi = new Vector3(4.4f, 0.1f, 0);
			arah = 90;
		}
		else if (tujuan == "Lobi" && asal == "Level1")
		{
			posisi = new Vector3(0, 0.1f, -2.8f);
			arah = 180;
		}
		else if (tujuan == "Aula")
		{
			if (asal == "Level2")
			{
				posisi = new Vector3(3.5f, 0.1f, 0);
				arah = 90;
			}
			else if (asal == "Level3")
			{
				posisi = new Vector3(0, 0.1f, -1.6f);
				arah = 180;
			}
			else
			{
				posisi = new Vector3(-3.5f, 0.1f, 0);
				arah = -90;
			}
		}

		_pemain.Position = posisi;
		_pemain.RotationDegrees = new Vector3(0, arah, 0);
	}

	private void SiapkanPintu(string tujuan)
	{
		if (tujuan == "Aula")
		{
			Buka("PintuBarat");
			Buka("PintuTimur");
			Buka("PintuUtara");

			// pintu barat belum punya pemicu
			BuatPemicu("Level1", new Vector3(-4.9f, 1, 0), new Vector3(0.8f, 2, 1.8f));
		}

		if (tujuan == "Level1")
		{
			// pintu selatan Level 1 kembali ke lobi
			Buka("PintuMasuk");
			BuatPemicu("Lobi", new Vector3(0, 1, 5.5f), new Vector3(1.8f, 2, 0.8f));
		}

		if (tujuan == "Level3")
		{
			BuatPemicu("Aula", new Vector3(0, 1, 5.5f), new Vector3(1.8f, 2, 0.8f));
		}

		foreach (Node n in GetTree().GetNodesInGroup("pemicu_pindah"))
		{
			if (n is PemicuPindah p && _ruang.IsAncestorOf(p))
			{
				p.PemainMasuk += Pindah;
			}
		}

		// pintu keluar setiap level selalu terbuka
		if (tujuan.StartsWith("Level"))
		{
			BukaKeluar(tujuan);
		}
	}

	private void BuatPemicu(string tujuan, Vector3 posisi, Vector3 ukuran)
	{
		var pemicu = new PemicuPindah();
		pemicu.Tujuan = tujuan;
		pemicu.Position = posisi;

		var bentuk = new CollisionShape3D();
		bentuk.Shape = new BoxShape3D
		{
			Size = ukuran
		};

		pemicu.AddChild(bentuk);
		_ruang.AddChild(pemicu);
	}

	private void BukaKeluar(string level)
	{
		Buka(level == "Level1" ? "PintuKeAula" : "PintuMasuk");

		foreach (Node n in GetTree().GetNodesInGroup("pemicu_pindah"))
		{
			if (n is PemicuPindah p && _ruang.IsAncestorOf(p))
			{
				p.Aktif = true;
			}
		}
	}

	private void Buka(string namaPintu)
	{
		var pintu = _ruang.GetNodeOrNull<Node3D>(namaPintu);

		if (pintu == null)
		{
			return;
		}

		foreach (Node n in pintu.FindChildren("*", "CollisionShape3D", true, false))
		{
			n.SetDeferred(CollisionShape3D.PropertyName.Disabled, true);
		}

		var model = pintu.GetNodeOrNull<Node3D>("Model");

		if (model != null)
		{
			model.Visible = false;
		}
	}
}
