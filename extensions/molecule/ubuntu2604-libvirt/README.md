# Ubuntu 26.04 libvirt smoke test

This scenario installs the latest Nextcloud with Ubuntu's PHP 8.5, Apache,
Redis, SQLite, and a self-signed certificate. The credentials are for the
disposable VM only. SQLite and the certificate are not production defaults.

Install Molecule, the Vagrant driver (`molecule-plugins[vagrant]`), the
`community.vagrant` collection, Vagrant with the `vagrant-libvirt` plugin,
and the collection's dependencies. Install the pinned libvirt box first:

```sh
vagrant box add cloudsoe/ubuntu-26.04 https://boxes.cloudsoe.com/cloudsoe/ubuntu-26.04.json --provider libvirt --box-version 202611.15.0
molecule converge -s ubuntu2604-libvirt
molecule verify -s ubuntu2604-libvirt
```

The box is a third-party image based on Ubuntu's cloud image. Vagrant verifies
its checksum using the publisher's metadata. `molecule destroy -s
ubuntu2604-libvirt` removes the disposable VM when finished.
