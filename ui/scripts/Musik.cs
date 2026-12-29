using Godot;

public partial class Musik : AudioStreamPlayer
{
	[Export] public AudioStream LaguMenu;
	[Export] public AudioStream LaguGame;
	[Export] public float Volume = -12;

	private Tween _fade;

	public void Mainkan(AudioStream lagu)
	{
		_fade?.Kill();
		VolumeDb = Volume;
		if (Stream == lagu && Playing) return;
		Stream = lagu;
		Play();
	}

	public void Hentikan()
	{
		_fade?.Kill();
		_fade = CreateTween();
		_fade.TweenProperty(this, "volume_db", -60.0f, 0.5);
		_fade.TweenCallback(Callable.From(() => Stop()));
	}
}
